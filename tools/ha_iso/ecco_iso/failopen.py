"""The FAIL-OPEN matrix: from a PERMISSIVE baseline (every gate open) make each dongle entity unavailable, unknown and stale, and look for permissive
outputs that STAY permissive although the entity they depend on is gone.

Why a second matrix: the first (matrix.py) starts from the restrictive normal_night baseline, so "nothing turned into OK" only proves that unavailability does not make a
restrictive state permissive. The question that matters for the safety gates is the other half: with every gate OPEN, does losing an input close it (fail closed) or does the
gate stay open (fail OPEN)?

Method (all SIMULATED: a real Home Assistant engine, a simulated dongle):
 1. the dependency graph of the template entities (derived entity -> the entity ids its templates mention), transitive;
 2. the baseline: the instance in a permissive profile (profiles.py); the PERMISSIVE set = derived sensors and binary sensors whose baseline reads an OK-class word
    (the same classifier as matrix.py) AND that depend, directly or through other derived entities, on at least one dongle entity;
 3. for every dongle entity E that some permissive output depends on, and every condition: set E, settle, read; an output that still reads OK is a CANDIDATE
    (STAYS_OK). Then restore E and wait until every permissive output is OK again (a delay_on of the packages may take a minute) before the next step.
 4. candidates are TRIAGED by a person from the evidence line (the template text around the reference, the dependency path). Many are benign (a display attribute, a
    time-based template that re-renders at the next minute: the report says which condition and how long it waited).
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

from . import logs, paths, profiles
from .client import Ha
from .matrix import (BAD_POLARITY, DONGLE_RE, ID_RE, NEG_RE, _log_tail, _ok_class, _snap, cause_line, derived_text_index)


def time_triggered(pkg_dir: Path) -> set[str]:
    """Derived entities of a template block that has a time_pattern (or time) trigger: they re-render at the minute, so a 2 s settle cannot show their reading. Those outputs are
    not judged by the per-entity matrix; the whole-dongle run (matrix --global, 75 s) covers them."""
    from . import declared, yamlscan

    out: set[str] = set()
    for f in sorted(pkg_dir.glob("*.yaml")):
        d = yamlscan.plain_load(f) or {}
        for block in d.get("template") or []:
            if not isinstance(block, dict):
                continue
            trig = block.get("triggers") or block.get("trigger") or []
            trig = trig if isinstance(trig, list) else [trig]
            if not any(isinstance(x, dict) and (x.get("trigger") or x.get("platform")) in ("time_pattern", "time") for x in trig):
                continue
            for dom in declared.TEMPLATE_DOMAINS:
                for e in block.get(dom) or []:
                    if isinstance(e, dict) and e.get("name"):
                        out.add(f"{dom}.{declared.slugify(e['name'])}")
    return out


def kind_of(eid: str, dc) -> str:
    """ALARM_STAYS_QUIET: the output is an alarm (OK = off): it stays quiet without its input (needs its own 'dongle unavailable' alert); GATE_STAYS_OPEN: a permit / health word."""
    return "ALARM_STAYS_QUIET" if (dc in BAD_POLARITY or NEG_RE.search(eid)) else "GATE_STAYS_OPEN"


_JINJA_RE = re.compile(r"\{\{.*?\}\}|\{%.*?%\}", re.S)


def _jinja_text(node) -> str:
    """Every string under `node`, reduced to its Jinja segments ({{ ... }} and {% ... %}): an entity id in PROSE (a note, a summary, a description) is not a dependency, an id inside
    an expression is."""
    out: list[str] = []

    def walk(n):
        if isinstance(n, str):
            out.extend(_JINJA_RE.findall(n))
        elif isinstance(n, dict):
            for v in n.values():
                walk(v)
        elif isinstance(n, (list, tuple)):
            for v in n:
                walk(v)

    walk(node)
    return " ".join(out)


def template_texts(pkg_dir: Path) -> dict[str, tuple[str, str]]:
    """derived entity id -> (the Jinja segments of its state and availability templates, those of its attribute templates). Prose outside the delimiters is left out."""
    from . import declared, yamlscan

    idx: dict[str, tuple[str, str]] = {}
    for f in sorted(pkg_dir.glob("*.yaml")):
        d = yamlscan.plain_load(f) or {}
        for block in d.get("template") or []:
            if not isinstance(block, dict):
                continue
            for dom in declared.TEMPLATE_DOMAINS:
                for e in block.get(dom) or []:
                    if isinstance(e, dict) and e.get("name"):
                        idx[f"{dom}.{declared.slugify(e['name'])}"] = (_jinja_text([e.get("state"), e.get("availability")]), _jinja_text(e.get("attributes")))
    return idx


def state_text_index(pkg_dir: Path) -> dict[str, str]:
    """what the VALUE of each derived entity is computed from: its state and availability templates, plus the attribute templates of every entity whose attribute it reads with
    state_attr('<id>', ...) (the readiness gate reads the facts of a core sensor that way)."""
    tt = template_texts(pkg_dir)
    attr_read = re.compile(r"state_attr\(\s*['\"]([a-z_]+\.[a-z0-9_]+)['\"]")
    out: dict[str, str] = {}
    for eid, (st, _at) in tt.items():
        extra = " ".join(tt[b][1] for b in attr_read.findall(st) if b in tt)
        out[eid] = st + " " + extra
    return out


def dependency_graph(pkg_dir: Path) -> dict[str, set[str]]:
    """derived entity id -> every entity id its value is computed from (itself excluded)."""
    g: dict[str, set[str]] = {}
    for eid, txt in state_text_index(pkg_dir).items():
        g[eid] = {i for i in ID_RE.findall(txt) if i != eid}
    return g


def reach(g: dict[str, set[str]], start: str, seen: set | None = None) -> set[str]:
    out: set[str] = set()
    stack = [start]
    seen = seen if seen is not None else set()
    while stack:
        e = stack.pop()
        if e in seen:
            continue
        seen.add(e)
        for d in g.get(e, ()):
            out.add(d)
            stack.append(d)
    return out


def path_to(g: dict[str, set[str]], src: str, dst: str, limit: int = 8) -> list[str]:
    """shortest dependency path src -> ... -> dst (entity ids), [] when none."""
    from collections import deque

    q = deque([[src]])
    seen = {src}
    while q:
        p = q.popleft()
        if len(p) > limit:
            continue
        for d in g.get(p[-1], ()):
            if d == dst:
                return p + [d]
            if d not in seen:
                seen.add(d)
                q.append(p + [d])
    return []


def permissive_set(base: dict, g: dict[str, set[str]]) -> dict[str, set[str]]:
    """permissive derived entity -> the dongle entities it depends on (transitively). Only entities with at least one dongle dependency."""
    out: dict[str, set[str]] = {}
    for k, (state, dc) in base.items():
        if _ok_class(k, state, dc) is not True:
            continue
        deps = {d for d in reach(g, k) if DONGLE_RE.fullmatch(d)}
        if deps:
            out[k] = deps
    return out


def wait_permissive(ha: Ha, max_s: float = 420.0, progress=print) -> bool:
    """After a scenario load the packages' own delays (up to 10 minutes for the legacy-writers stage, 60 s for the trust sensors) may still hold the permits closed: wait until the readiness gate
    and the charge start gate read open, so the baseline snapshot is the PERMISSIVE one. Returns False (and says so) when they did not open."""
    t0 = time.time()
    r = g = None
    while time.time() - t0 < max_s:
        r = (ha.state("sensor.ecco_readiness_gentle") or {}).get("state")
        g = (ha.state("binary_sensor.ecco_charge_start_allowed") or {}).get("state")
        if r in ("ATTENDED_READY", "UNATTENDED_READY") and g == "on":
            return True
        time.sleep(5)
    progress(f"wait_permissive: the permits did not open within {max_s:.0f} s (readiness {r}, charge start gate {g}): the baseline is NOT fully permissive")
    return False


def run_failopen(lane: str, name: str, port: int, src_pkgs: Path, *, conditions=("unavailable", "unknown"), settle_s: float = 2.0, stale_settle_s: float = 3.0,
                 only: list[str] | None = None, limit: int = 0, restore_max_s: float = 150.0, scenario: str = "normal_night", progress=print) -> dict:
    cfg = paths.config_dir(lane, name)
    ha = Ha(cfg, port)
    table = json.loads((paths.SIM_SRC / "entities.json").read_text())["entities"]
    ids = {r["entity_id"] for r in table}
    g = dependency_graph(src_pkgs)
    tindex = state_text_index(src_pkgs)
    slow = time_triggered(src_pkgs)
    ha.call("ecco_dongle_sim", "load_scenario", {"name": scenario})
    profiles.restage(ha)      # the load resets the simulated dongle: put the owner's staging on it back
    time.sleep(8)
    base_open = wait_permissive(ha, progress=progress)
    base = _snap(ha)
    perm = {k: v for k, v in permissive_set(base, g).items() if k not in slow}
    skipped_slow = sorted(k for k in permissive_set(base, g) if k in slow)
    slow_all = set(slow)
    dependents: dict[str, set[str]] = {}
    for p, deps in perm.items():
        for d in deps:
            dependents.setdefault(d, set()).add(p)
    targets = sorted(d for d in dependents if d in ids)
    if only:
        targets = [t for t in targets if t in only]
    if limit:
        targets = targets[:limit]
    progress(f"fail-open matrix: {len(perm)} permissive outputs, {len(targets)} dongle entities they depend on, conditions {list(conditions)}")
    logp = cfg / "home-assistant.log"
    findings, closed, restore_slow = [], 0, []
    t0 = time.time()
    for n, eid in enumerate(targets, 1):
        key = eid.split(".", 1)[1][len("ecco_clock_dongle_"):]
        deps_p = sorted(dependents[eid])
        for cond in conditions:
            off = logp.stat().st_size if logp.exists() else 0
            ha.call("ecco_dongle_sim", "set_condition", {"keys": [key], "condition": cond, "stale_age_s": 7200})
            time.sleep(stale_settle_s if cond == "stale" else settle_s)
            cur = _snap(ha)
            text, _ = _log_tail(logp, off)
            for p in deps_p:
                state = cur.get(p, (None, None))[0]
                if state is None:
                    continue
                if _ok_class(p, state, cur[p][1]) is True and str(state) == str(base[p][0]):
                    pth = path_to(g, p, eid)
                    via_slow = any(n in slow_all for n in pth[1:-1])
                    findings.append({"dongle": eid, "condition": cond, "output": p, "baseline": str(base[p][0])[:40], "now": str(state)[:40],
                                     "kind": "VIA_TIME_TRIGGER" if via_slow else kind_of(p, base[p][1]),
                                     "path": pth, "cause": cause_line(eid, pth[-2] if len(pth) > 1 else p, tindex)})
                else:
                    closed += 1
            for r in logs.parse_log(text):
                if r["level"] in ("WARNING", "ERROR", "CRITICAL") and logs.classify(r)[0] in ("OURS", "UNCLASSIFIED"):
                    findings.append({"dongle": eid, "condition": cond, "output": "(log)", "kind": "TEMPLATE_ERROR", "now": r["msg"][:200], "baseline": "", "path": [], "cause": ""})
                    break
            ha.call("ecco_dongle_sim", "set_condition", {"keys": [key], "condition": "ok"})
            # wait until every permissive output of this entity reads its baseline again (a package delay_on may take a minute)
            t1 = time.time()
            while time.time() - t1 < restore_max_s:
                time.sleep(2.0)
                now = _snap(ha)
                if all(str(now.get(p, (None,))[0]) == str(base[p][0]) for p in deps_p):
                    break
            else:
                restore_slow.append({"dongle": eid, "condition": cond, "waited_s": restore_max_s})
        if n % 10 == 0:
            progress(f"fail-open {n}/{len(targets)} entities, {len(findings)} findings, {closed} closing readings, {time.time() - t0:.0f} s")
    ha.call("ecco_dongle_sim", "load_scenario", {"name": scenario})
    profiles.restage(ha)      # the load resets the simulated dongle: put the owner's staging on it back
    return {"scenario": scenario, "conditions": list(conditions), "permissive_outputs": {k: sorted(v) for k, v in perm.items()}, "time_triggered_not_judged": skipped_slow, "targets": targets,
            "elapsed_s": round(time.time() - t0), "closing_readings": closed, "restore_slow": restore_slow, "findings": findings, "baseline_fully_permissive": base_open}


def render(rep: dict, label: str) -> str:
    F = rep["findings"]
    L = [f"# Fail-open matrix: {label} (SIMULATED)", "",
         f"baseline: {rep['scenario']} with a permissive profile; {len(rep['permissive_outputs'])} permissive outputs; {len(rep['targets'])} dongle entities they depend on x {rep['conditions']}; "
         f"{rep['elapsed_s']} s; {rep['closing_readings']} readings where the output closed or went unavailable; candidates {len(F)}; slow restores {len(rep['restore_slow'])}; "
         f"baseline fully permissive (readiness gate and charge start gate open): {rep.get('baseline_fully_permissive')}", "",
         f"{len(rep.get('time_triggered_not_judged', []))} permissive outputs re-render only at the minute (time_pattern templates) and are NOT judged here (a 2 s settle cannot show them): the whole-dongle matrix covers them.",
         "A candidate is an output that depends on the entity and still reads its permissive baseline value after the settle. GATE_STAYS_OPEN (a permit or health word) is a question for a person; "
         "ALARM_STAYS_QUIET (an alarm that reads off) means the alarm cannot see the loss of that input (the separate dongle-unavailable alarm must). VIA_TIME_TRIGGER: the reading goes through a "
         "template that re-renders only at the minute or every 5 minutes (HA-ISO-08: it keeps its last good value meanwhile); the whole-dongle run covers it. A 'stale' condition leaves the value "
         "unchanged, so only a template that reads an age can react to it. Dependencies come from the state and availability templates only.", ""]
    by: dict[tuple, list] = {}
    for f in F:
        by.setdefault((f["output"], f["kind"]), []).append(f)
    L += ["| permissive output | kind | stays OK when (dongle entity: conditions) | path (one) | evidence |", "|---|---|---|---|---|"]
    for (out, kind), v in sorted(by.items()):
        who: dict[str, set] = {}
        for x in v:
            who.setdefault(x["dongle"].split(".", 1)[1][18:], set()).add(x["condition"][:4])
        w = "; ".join(f"{k}: {','.join(sorted(c))}" for k, c in sorted(who.items())[:6]) + (f" +{len(who) - 6}" if len(who) > 6 else "")
        pth = " > ".join(x.split(".", 1)[1][:34] for x in (v[0]["path"] or [])[:6])
        L.append(f"| `{out}` | {kind} | {w} | {pth} | {v[0]['cause'].replace('|', '/')[:150] or v[0]['now'].replace('|', '/')[:150]} |")
    return "\n".join(L)


def run_restrictive(lane: str, name: str, port: int, src_pkgs: Path, scenarios: list[str], *, conditions=("unavailable", "unknown"), settle_s: float = 2.0,
                    base_scenario: str = "normal_night", limit: int = 0, progress=print) -> dict:
    """The restrictive half: from each RESTRICTIVE dongle scenario (supervision startup, stale CT, no profile, latched recovery, grid outage ...), with the owner-side
    profile still applied, find the permissive outputs that are CLOSED by that scenario, then make each dongle entity they depend on unavailable / unknown and look for an
    output that OPENS (a TO_OK reading = fail OPEN). Same classifier as the permissive half; the profile must be applied before (profiles.py)."""
    cfg = paths.config_dir(lane, name)
    ha = Ha(cfg, port)
    table = json.loads((paths.SIM_SRC / "entities.json").read_text())["entities"]
    ids = {r["entity_id"] for r in table}
    g = dependency_graph(src_pkgs)
    ha.call("ecco_dongle_sim", "load_scenario", {"name": base_scenario})
    profiles.restage(ha)      # the load resets the simulated dongle: put the owner's staging on it back
    time.sleep(10)
    base_open = wait_permissive(ha, progress=progress)
    perm = permissive_set(_snap(ha), g)
    findings, per_scenario = [], {}
    t0 = time.time()
    for sc in scenarios:
        ha.call("ecco_dongle_sim", "load_scenario", {"name": sc})
        profiles.restage(ha)      # the load resets the simulated dongle: put the owner's staging on it back
        time.sleep(10)
        snap = _snap(ha)
        blocked = sorted(p for p in perm if p in snap and _ok_class(p, snap[p][0], snap[p][1]) is not True)
        dep: dict[str, list[str]] = {}
        for p in blocked:
            for d in perm[p]:
                if d in ids:
                    dep.setdefault(d, []).append(p)
        targets = sorted(dep)[: limit or None]
        per_scenario[sc] = {"closed_outputs": len(blocked), "dongle_entities": len(targets), "closed": blocked[:80]}
        progress(f"restrictive {sc}: {len(blocked)} permissive outputs are closed here; perturbing {len(targets)} dongle entities x {list(conditions)}")
        for eid in targets:
            key = eid.split(".", 1)[1][len("ecco_clock_dongle_"):]
            for cond in conditions:
                ha.call("ecco_dongle_sim", "set_condition", {"keys": [key], "condition": cond, "stale_age_s": 7200})
                time.sleep(settle_s)
                cur = _snap(ha)
                for p in dep[eid]:
                    if p in cur and _ok_class(p, cur[p][0], cur[p][1]) is True:
                        pth = path_to(g, p, eid)
                        findings.append({"scenario": sc, "dongle": eid, "condition": cond, "output": p, "baseline": str(snap[p][0])[:40], "now": str(cur[p][0])[:40],
                                         "kind": "ALARM_CLEARS" if kind_of(p, snap[p][1]) == "ALARM_STAYS_QUIET" else "TO_OK", "path": pth})
                ha.call("ecco_dongle_sim", "set_condition", {"keys": [key], "condition": "ok"})
                time.sleep(0.8)
    ha.call("ecco_dongle_sim", "load_scenario", {"name": base_scenario})
    profiles.restage(ha)      # the load resets the simulated dongle: put the owner's staging on it back
    return {"scenarios": per_scenario, "conditions": list(conditions), "elapsed_s": round(time.time() - t0), "findings": findings, "baseline_fully_permissive": base_open,
            "permissive_outputs": len(perm)}


def render_restrictive(rep: dict, label: str) -> str:
    L = [f"# Fail-open matrix, restrictive baselines: {label} (SIMULATED)", "",
         f"{len(rep['scenarios'])} scenarios x conditions {rep['conditions']}; {rep.get('permissive_outputs', '?')} permissive outputs in the baseline (fully permissive: {rep.get('baseline_fully_permissive')}); {rep['elapsed_s']} s; TO_OK readings (a permit that was closed OPENED: fail open): {sum(1 for f in rep['findings'] if f['kind'] == 'TO_OK')}; "
         f"ALARM_CLEARS readings (an alarm condition that was ON went OFF when its input went away: the alert package LATCHES until the owner's reset, so this is not a clear by itself): {sum(1 for f in rep['findings'] if f['kind'] == 'ALARM_CLEARS')}", "",
         "| scenario | permissive outputs closed by it | dongle entities perturbed | TO_OK readings |", "|---|---|---|---|"]
    for sc, v in rep["scenarios"].items():
        L.append(f"| {sc} | {v['closed_outputs']} | {v['dongle_entities']} | {sum(1 for f in rep['findings'] if f['scenario'] == sc and f['kind'] == 'TO_OK')} |")
    if rep["findings"]:
        L += ["", "| scenario | kind | output | changes when | path |", "|---|---|---|---|---|"]
        for f in rep["findings"][:200]:
            L.append(f"| {f['scenario']} | {f['kind']} | `{f['output']}` | {f['dongle'].split('.', 1)[1][18:]}: {f['condition']} ({f['baseline']} -> {f['now']}) | {' > '.join(x.split('.', 1)[1][:30] for x in f['path'][:6])} |")
    return "\n".join(L)
