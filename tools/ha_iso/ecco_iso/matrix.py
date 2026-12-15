"""The unavailable-entity matrix: for every dongle entity the packages read, make it unavailable, then unknown, then stale (an old
timestamp), settle, and compare every derived (non-dongle) sensor and binary sensor with a control snapshot taken just before.

Findings per (dongle entity, condition, derived entity):
  WORD_TO_NUMBER   a status word turned into a number (a safe word lost)                       severity by the derived entity's role
  NUMERIC_TO_ZERO  a number became 0 (an `| float(0)` style default hides the outage)           MINOR, MAJOR when the entity is a gate/readiness/guard input
  TO_OK            a state that was NOT ok became ok (fail OPEN)                                 BLOCKER candidate, always triaged by a person
  TEMPLATE_ERROR   a template error or warning of ours appeared in the log during the step       MAJOR (it must fail closed AND stay quiet)
  RAW_UNAVAILABLE  the derived entity itself reads unavailable/unknown (acceptable fail-closed; counted, listed in the JSON only)
The control snapshots (two, one second apart, before each step) remove entities that change by themselves (the simulator's drift).
Evidence class: SIMULATED. The simulator's baseline is the normal_night scenario unless --scenario says otherwise.
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

from . import logs, paths, profiles
from .client import Ha

ID_RE = re.compile(r"\b((?:sensor|binary_sensor|number|select|switch|button|input_\w+|script|automation|timer|counter)\.[a-z0-9_]+)")
DONGLE_RE = re.compile(r"\b((?:sensor|binary_sensor|number|select|switch|button)\.ecco_clock_dongle_[a-z0-9_]+)")
# the words of the packages' permits and health sensors that mean "go": the readiness gate (ATTENDED_READY / UNATTENDED_READY), the schedule gates (CLEAR), the start-inhibit sync (IN_SYNC) and the
# usual health and trust words. A permit whose word is missing here is NEVER tested by the fail-open matrix (the readiness gate and both schedule gates were missing until 14 Dec 2026, 19:40 UTC).
OK_WORDS = {"ok", "ready", "allowed", "allow", "safe", "healthy", "verified", "supervised", "valid", "trusted", "true", "yes", "pass", "complete", "connected", "fresh",
            "attended_ready", "unattended_ready", "clear", "in_sync"}
BAD_POLARITY = {"problem", "safety", "tamper", "smoke", "gas", "moisture", "lock", "running"}
NEG_RE = re.compile(r"alert|latch|fault|lost|stuck|blind|overdue|holding|unavailable|problem|untrusted|expired|stale|stall|bypass|refus|block", re.I)
ROLE_RE = re.compile(r"ready|readiness|gate|guard|start|health|alert|latch|allowed|safe|trusted|valid|permit|lease|supervis|recover|f4|protect|block", re.I)
NUM_RE = re.compile(r"^-?\d+(\.\d+)?$")


def referenced_dongle_ids(pkg_dir: Path, table_ids: set[str]) -> list[str]:
    ids = set()
    for f in pkg_dir.glob("*.yaml"):
        ids |= set(DONGLE_RE.findall(f.read_text(encoding="utf-8")))
    return sorted(i for i in ids if i in table_ids)


def derived_text_index(pkg_dir: Path) -> dict[str, str]:
    """derived entity id -> the text of its template block (for the one-line cause)."""
    from . import declared, yamlscan

    idx: dict[str, str] = {}
    for f in sorted(pkg_dir.glob("*.yaml")):
        d = yamlscan.plain_load(f) or {}
        for block in d.get("template") or []:
            if not isinstance(block, dict):
                continue
            for dom in declared.TEMPLATE_DOMAINS:
                for e in block.get(dom) or []:
                    if isinstance(e, dict) and e.get("name"):
                        idx[f"{dom}.{declared.slugify(e['name'])}"] = json.dumps(e, default=str)
    return idx


def _snap(ha: Ha) -> dict:
    out = {}
    for s in ha.states():
        eid = s["entity_id"]
        dom = eid.split(".")[0]
        if dom in ("sensor", "binary_sensor") and ".ecco_clock_dongle_" not in eid:
            out[eid] = (s["state"], s["attributes"].get("device_class"))
    return out


def _ok_class(eid: str, state: str, dc) -> bool | None:
    st = str(state).strip().lower()
    if eid.startswith("binary_sensor."):
        if st not in ("on", "off"):
            return None
        if dc in BAD_POLARITY or NEG_RE.search(eid):
            return st == "off"          # an alert, latch or fault sensor is OK when it is off
        return (st == "on") if ROLE_RE.search(eid) else None
    return True if st in OK_WORDS else (False if st and not NUM_RE.match(st) and st not in ("unknown", "unavailable") else None)


CLOCKLIKE_RE = re.compile(r"(_age|_since|_remaining|_elapsed|_last_|_next_|_ago)(_|$)|age$")


def classify(eid: str, old: tuple, new: tuple) -> str | None:
    o, n = str(old[0]), str(new[0])
    if o == n:
        return None
    if CLOCKLIKE_RE.search(eid.split(".", 1)[1]):
        return "CHANGED"      # a counter of elapsed time restarts when its automation runs: not an outage reading
    if n in ("unavailable", "unknown"):
        return "RAW_UNAVAILABLE"
    if not NUM_RE.match(o) and o not in ("unknown", "unavailable", "") and NUM_RE.match(n):
        return "WORD_TO_NUMBER"
    if NUM_RE.match(o) and NUM_RE.match(n) and float(n) == 0.0 and float(o) != 0.0:
        return "NUMERIC_TO_ZERO"
    if _ok_class(eid, o, old[1]) is False and _ok_class(eid, n, new[1]) is True:
        return "TO_OK"
    return "CHANGED"


def severity(kind: str, eid: str) -> str:
    role = bool(ROLE_RE.search(eid))
    if kind == "TO_OK":
        return "BLOCKER-candidate"
    if kind == "WORD_TO_NUMBER":
        return "MAJOR" if role else "MINOR"
    if kind == "NUMERIC_TO_ZERO":
        return "MAJOR" if role else "MINOR"
    if kind == "TEMPLATE_ERROR":
        return "MAJOR"
    return "INFO"


def _log_tail(path: Path, offset: int) -> tuple[str, int]:
    if not path.exists():
        return "", 0
    with open(path, "rb") as f:
        f.seek(offset)
        data = f.read()
    return data.decode("utf-8", errors="replace"), offset + len(data)


def cause_line(dongle_eid: str, derived_eid: str, tindex: dict) -> str:
    txt = tindex.get(derived_eid, "")
    short = dongle_eid
    for m in re.finditer(re.escape(short), txt):
        seg = txt[max(0, m.start() - 60): m.end() + 90].replace("\\n", " ").replace("\\\"", '"')
        return re.sub(r"\s+", " ", seg)[:170]
    return "(indirect: through another derived entity)"


def recovering_permits(steady: dict, now: dict) -> set:
    """Derived entities that read OK-class at the STEADY baseline and do not now: they are closed by an earlier step and are still reopening (a package delay_on), so this step must not judge them."""
    return {k for k in now if k in steady and _ok_class(k, steady[k][0], steady[k][1]) is True and _ok_class(k, now[k][0], now[k][1]) is not True}


def run_matrix(lane: str, name: str, port: int, src_pkgs: Path, *, conditions=("unavailable", "unknown", "stale"), settle_s: float = 1.2,
               only: list[str] | None = None, scenario: str = "normal_night", limit: int = 0, progress=print) -> dict:
    cfg = paths.config_dir(lane, name)
    ha = Ha(cfg, port)
    table = json.loads((paths.SIM_SRC / "entities.json").read_text())["entities"]
    ids = {r["entity_id"] for r in table}
    targets = only or referenced_dongle_ids(src_pkgs, ids)
    if limit:
        targets = targets[:limit]
    tindex = derived_text_index(src_pkgs)
    logp = cfg / "home-assistant.log"
    ha.call("ecco_dongle_sim", "load_scenario", {"name": scenario})
    profiles.restage(ha)      # the load resets the simulated dongle: put the owner's staging on it back
    time.sleep(3)
    # the STEADY baseline: the permits of the packages open by their own delays (60 s for the trust sensors, up to 5 minutes for the time-triggered TOU templates) after a scenario load, and close and
    # reopen by those delays after every perturbation. A derived entity that is not at its steady value when a step starts is RECOVERING from an earlier step: it is not judged in this step
    # (otherwise its reopening is charged to whichever entity is perturbed next: ten false TO_OK readings in the first run on cfe3643). Only permits (OK-class at the steady baseline) are held back this way;
    # a measurement that drifts is still judged for a word turning into a number or a number into zero.
    from .failopen import wait_permissive      # lazy: failopen imports this module

    base_open = wait_permissive(ha, progress=progress)
    time.sleep(5)
    steady = _snap(ha)
    findings: list[dict] = []
    t0 = time.time()
    counts = {c: 0 for c in conditions}
    skipped_recovering = 0
    for n, eid in enumerate(targets, 1):
        key = eid.split(".", 1)[1][len("ecco_clock_dongle_"):]
        for cond in conditions:
            a = _snap(ha)
            time.sleep(0.8)
            b = _snap(ha)
            recovering = recovering_permits(steady, b)
            noisy = {k for k in a if a[k][0] != b[k][0]} | recovering
            skipped_recovering += len(recovering)
            _, off = _log_tail(logp, 0) if False else ("", logp.stat().st_size if logp.exists() else 0)
            ha.call("ecco_dongle_sim", "set_condition", {"keys": [key], "condition": cond, "stale_age_s": 7200})
            time.sleep(settle_s)
            c = _snap(ha)
            text, _ = _log_tail(logp, off)
            ha.call("ecco_dongle_sim", "set_condition", {"keys": [key], "condition": "ok"})
            time.sleep(0.6)
            for k in sorted(c):
                if k in noisy or k not in b:
                    continue
                kind = classify(k, b[k], c[k])
                if kind in (None,):
                    continue
                counts[cond] += 1
                if kind == "CHANGED":
                    continue
                findings.append({"dongle": eid, "condition": cond, "derived": k, "kind": kind, "from": str(b[k][0])[:60], "to": str(c[k][0])[:60],
                                 "severity": severity(kind, k), "cause": cause_line(eid, k, tindex)})
            errs = [r for r in logs.parse_log(text) if r["level"] in ("WARNING", "ERROR", "CRITICAL") and logs.classify(r)[0] in ("OURS", "UNCLASSIFIED")]
            for r in errs[:3]:
                findings.append({"dongle": eid, "condition": cond, "derived": "(log)", "kind": "TEMPLATE_ERROR", "from": "", "to": "",
                                 "severity": "MAJOR", "cause": r["msg"][:200]})
        if n % 20 == 0:
            progress(f"matrix {n}/{len(targets)} entities, {len(findings)} findings, {time.time() - t0:.0f} s")
    ha.call("ecco_dongle_sim", "load_scenario", {"name": scenario})
    profiles.restage(ha)      # the load resets the simulated dongle: put the owner's staging on it back
    # group: the same (dongle entity -> derived entity) pair across conditions is one finding
    return {"scenario": scenario, "conditions": list(conditions), "targets": len(targets), "elapsed_s": round(time.time() - t0),
            "changed_counts": counts, "findings": findings, "baseline_fully_permissive": base_open, "readings_skipped_while_recovering": skipped_recovering}


def render(rep: dict, label: str) -> str:
    F = rep["findings"]
    by = {}
    for f in F:
        by.setdefault((f["derived"], f["kind"], f["severity"]), []).append(f)
    L = [f"# Unavailable-entity matrix: {label} (SIMULATED)", "",
         f"scenario {rep['scenario']}; {rep['targets']} dongle entities x {rep['conditions']}; {rep['elapsed_s']} s; findings {len(F)}; derived entities affected {len({f['derived'] for f in F})}; "
         f"baseline fully permissive: {rep.get('baseline_fully_permissive')}; readings not judged because the derived entity was still recovering from an earlier step: {rep.get('readings_skipped_while_recovering')}", ""]
    for sev in ("BLOCKER-candidate", "MAJOR", "MINOR"):
        rows = [(k, v) for k, v in by.items() if k[2] == sev]
        L.append(f"## {sev} ({len(rows)} derived entity / kind pairs)")
        L.append("")
        L.append("| derived entity | kind | caused by (dongle entities, conditions) | from -> to | cause (one line) |")
        L.append("|---|---|---|---|---|")
        for (d, kind, _s), v in sorted(rows, key=lambda x: x[0])[:150]:
            who = sorted({x["dongle"].split(".", 1)[1][18:] + ":" + x["condition"][:4] for x in v})
            L.append(f"| `{d}` | {kind} | {', '.join(who[:4])}{' +%d' % (len(who) - 4) if len(who) > 4 else ''} | {v[0]['from']} -> {v[0]['to']} | {v[0]['cause'].replace('|', '/')} |")
        L.append("")
    return "\n".join(L)


def run_global(lane: str, name: str, port: int, *, conditions=("unavailable", "unknown", "stale"), wait_s: float = 75.0, scenario: str = "normal_night",
               progress=print) -> dict:
    """The WHOLE dongle at once, per condition, after a wait that covers the minute re-render of time-based templates and the 60 s delay_on of the
    dongle-unavailable alert: a table of every derived sensor and binary sensor with its baseline state and its state under each condition."""
    cfg = paths.config_dir(lane, name)
    ha = Ha(cfg, port)
    logp = cfg / "home-assistant.log"
    ha.call("ecco_dongle_sim", "load_scenario", {"name": scenario})
    profiles.restage(ha)      # the load resets the simulated dongle: put the owner's staging on it back
    time.sleep(8)
    base = _snap(ha)
    rows: dict[str, dict] = {k: {"baseline": v[0]} for k, v in base.items()}
    log_findings: dict[str, list] = {}
    for cond in conditions:
        off = logp.stat().st_size if logp.exists() else 0
        ha.call("ecco_dongle_sim", "set_condition", {"keys": ["ALL"], "condition": cond, "stale_age_s": 7200})
        time.sleep(wait_s)
        snap = _snap(ha)
        text, _ = _log_tail(logp, off)
        for k, v in snap.items():
            rows.setdefault(k, {"baseline": None})[cond] = v[0]
        log_findings[cond] = [{"level": r["level"], "msg": r["msg"][:200]} for r in logs.parse_log(text)
                              if r["level"] in ("WARNING", "ERROR", "CRITICAL") and logs.classify(r)[0] in ("OURS", "UNCLASSIFIED")][:40]
        ha.call("ecco_dongle_sim", "set_condition", {"keys": ["ALL"], "condition": "ok"})
        time.sleep(15)
        progress(f"global {cond} done")
    ha.call("ecco_dongle_sim", "load_scenario", {"name": scenario})
    profiles.restage(ha)      # the load resets the simulated dongle: put the owner's staging on it back
    return {"scenario": scenario, "wait_s": wait_s, "rows": rows, "log": log_findings}


def render_global(rep: dict, label: str) -> str:
    rows = rep["rows"]
    conds = [c for c in ("unavailable", "unknown", "stale") if any(c in r for r in rows.values())]
    L = [f"# Whole-dongle matrix: {label} (SIMULATED)", "",
         f"scenario {rep['scenario']}; every dongle entity set at once to each condition, read after {rep['wait_s']:.0f} s (covers the minute re-render and the 60 s delay_on). "
         "Only derived entities whose state differs from the baseline under at least one condition are listed.", ""]
    for c in conds:
        n_ok = [k for k, r in rows.items() if r.get(c) is not None and r.get(c) != r["baseline"] and _ok_class(k, r[c], None) is True]
        L.append(f"- under {c}: {sum(1 for r in rows.values() if c in r and r[c] != r['baseline'])} derived entities differ; {len(n_ok)} of them read an OK-class word: {', '.join(n_ok[:8])}")
    L += ["", "| derived entity | baseline | " + " | ".join(conds) + " |", "|---|---|" + "---|" * len(conds)]
    for k, r in sorted(rows.items()):
        if any(c in r and r[c] != r["baseline"] for c in conds):
            L.append(f"| `{k}` | {str(r['baseline'])[:24]} | " + " | ".join(str(r.get(c, '-'))[:24] for c in conds) + " |")
    for c in conds:
        L += ["", f"log findings of ours during {c} ({len(rep['log'].get(c, []))}):"] + [f"- {x['level']} {x['msg']}" for x in rep["log"].get(c, [])[:12]]
    return "\n".join(L)
