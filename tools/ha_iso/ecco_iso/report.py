"""Load report: what an isolated instance holds after boot versus what the packages declare, plus the classified log.

collect_load(ha, lane, name, boot) -> dict   (reads the running instance and its log; writes nothing)
restart_probe(ha, lane, name, ...) -> dict   (sets helper values, stops and starts the instance, compares)
render_markdown(data) -> str ; write_report(data, outdir, label)

Evidence class of everything in a report: SIMULATED (a real Home Assistant engine; a simulated dongle or none). Never a live result.
"""
from __future__ import annotations

import json
import time
from collections import Counter, defaultdict
from pathlib import Path

from . import declared, logs, paths, proc
from .client import Ha

VOLATILE_ATTRS = {"last_triggered", "last_changed", "last_updated", "last_reported", "current", "id", "remaining", "finishes_at", "last_run"}


def _boot_log_text(lane: str, name: str, boot: int | None) -> str:
    cfg, run = paths.config_dir(lane, name), paths.run_dir(lane, name)
    if boot is None:  # current boot
        p = cfg / "home-assistant.log"
    else:
        p = run / f"boot{boot}.log"
    return p.read_text(encoding="utf-8", errors="replace") if p.exists() else ""


def collect_load(ha: Ha, lane: str, name: str, boot: int | None = None, src_info: dict | None = None) -> dict:
    cfg, run = paths.config_dir(lane, name), paths.run_dir(lane, name)
    manifest = json.loads((run / "manifest.json").read_text())
    secrets_txt = (cfg / "secrets.yaml").read_text() if (cfg / "secrets.yaml").exists() else ""
    secret_vals = [ln.split(":", 1)[1].strip() for ln in secrets_txt.splitlines() if ":" in ln and not ln.startswith("#")]
    text = logs.redact(_boot_log_text(lane, name, boot), secret_vals)
    recs = logs.parse_log(text)
    summ = logs.summarise(recs)
    states = {s["entity_id"]: s for s in ha.states()}
    reg = ha.entity_registry()
    reg_ids = {r["entity_id"]: r for r in reg}
    decl, unnamed = declared.declared_entities(cfg / "packages")
    by_dom = defaultdict(lambda: Counter())
    for eid, s in states.items():
        st = s["state"]
        by_dom[eid.split(".")[0]]["unavailable" if st == "unavailable" else "unknown" if st == "unknown" else "ok"] += 1
    missing, unavailable, unknown, not_in_registry_only = [], [], [], []
    for eid, d in decl.items():
        s = states.get(eid)
        if s is None:
            missing.append({"entity_id": eid, **d, "in_registry": eid in reg_ids})
        elif s["state"] == "unavailable":
            unavailable.append({"entity_id": eid, **d, "restored": bool(s["attributes"].get("restored"))})
        elif s["state"] == "unknown":
            unknown.append({"entity_id": eid, **d})
    extra = sorted(e for e in states if e not in decl and e.split(".")[0] in ("input_boolean", "input_number", "input_text", "input_select",
                                                                              "input_datetime", "script", "automation", "timer", "counter"))
    disabled = logs.disabled_items(recs)
    gp = run / "isolation_guard.log"
    guard = sorted(set(gp.read_text(encoding="utf-8").splitlines())) if gp.exists() else []
    return {
        "isolation_guard_refusals": [g[20:] for g in guard],
        "label": manifest.get("name"),
        "manifest": manifest,
        "src_info": src_info or manifest.get("src_info") or {},
        "ha": ha.config().get("version"),
        "entities": len(states),
        "registry": len(reg),
        "by_domain": {k: dict(v) for k, v in sorted(by_dom.items())},
        "declared": len(decl),
        "declared_unnamed": unnamed,
        "declared_missing_from_state_machine": missing,
        "declared_unavailable": unavailable,
        "declared_unknown": unknown,
        "state_machine_extra_helpers": extra,
        "log_counts": summ["counts"],
        "log_total": summ["total"],
        "log_distinct": summ["distinct"],
        "disabled_by_validation": disabled,
        "invalid_config_records": logs.invalid_config_records(recs),
        "template_errors": logs.template_errors(recs),
        "log_records": len(recs),
        "system_log": [{"level": e.get("level"), "name": e.get("name"), "message": [str(m)[:300] for m in e.get("message", [])][:2],
                        "count": e.get("count")} for e in ha.system_log()][:60],
    }


def _snapshot(ha: Ha) -> dict:
    out = {}
    for s in ha.states():
        a = {k: v for k, v in s["attributes"].items() if k not in VOLATILE_ATTRS}
        out[s["entity_id"]] = {"state": s["state"], "attrs": a}
    return out


def _pick_helpers(ha: Ha, decl: dict) -> list[dict]:
    chosen = []
    states = {s["entity_id"]: s for s in ha.states()}
    per = Counter()
    for eid, d in decl.items():
        dom = eid.split(".")[0]
        if dom not in ("input_boolean", "input_number", "input_text", "input_select", "input_datetime", "timer") or per[dom] >= 2:
            continue
        s = states.get(eid)
        if not s or s["state"] in ("unavailable",):
            continue
        a = s["attributes"]
        cur = s["state"]
        if dom == "input_boolean":
            new, svc, data = ("off" if cur == "on" else "on"), ("turn_off" if cur == "on" else "turn_on"), {}
        elif dom == "input_number":
            lo, hi, step = float(a.get("min", 0)), float(a.get("max", 100)), float(a.get("step", 1))
            tgt = lo + round(((hi - lo) / 2) / step) * step
            if str(float(cur)) == str(float(tgt)):
                tgt = lo + step if lo + step <= hi else lo
            new, svc, data = str(float(tgt)), "set_value", {"value": tgt}
        elif dom == "input_text":
            new, svc, data = f"iso-restart-{per[dom]}", "set_value", {"value": f"iso-restart-{per[dom]}"}
            if int(a.get("max", 100)) < len(new):
                continue
        elif dom == "input_select":
            opts = a.get("options") or []
            if len(opts) < 2:
                continue
            new = opts[-1] if cur != opts[-1] else opts[0]
            svc, data = "select_option", {"option": new}
        elif dom == "input_datetime":
            if a.get("has_date") and a.get("has_time"):
                new, svc, data = "2026-12-01 03:04:05", "set_datetime", {"datetime": "2026-12-01 03:04:05"}
            elif a.get("has_time"):
                new, svc, data = "03:04:05", "set_datetime", {"time": "03:04:05"}
            else:
                new, svc, data = "2026-12-01", "set_datetime", {"date": "2026-12-01"}
        else:  # timer
            new, svc, data = "active", "start", {"duration": "01:00:00"}
        chosen.append({"entity_id": eid, "domain": dom, "service": svc, "data": data, "before": cur, "expect": new})
        per[dom] += 1
    return chosen


def restart_probe(lane: str, name: str, port: int, *, clock: str = "", extra_pythonpath: str = "", settle_s: float = 8.0) -> dict:
    cfg = paths.config_dir(lane, name)
    ha = Ha(cfg, port)
    decl, _ = declared.declared_entities(cfg / "packages")
    picks = _pick_helpers(ha, decl)
    for p in picks:
        try:
            ha.call(p["domain"], p["service"], {"entity_id": p["entity_id"], **p["data"]})
        except Exception as e:  # noqa: BLE001
            p["call_error"] = str(e)[:200]
    time.sleep(3)
    for p in picks:
        s = ha.state(p["entity_id"])
        p["set_to"] = s["state"] if s else None
    time.sleep(settle_s)  # let the recorder commit and RestoreState dump
    before = _snapshot(ha)
    if clock:
        clock = str(ha.template("{{ now().isoformat() }}")).strip()     # the simulated clock CONTINUES across the restart (it must not jump back to the start time)
    t0 = time.time()
    res = proc.restart(lane, name, clock=clock, extra_pythonpath=extra_pythonpath)
    ok = bool(res.get("start", {}).get("running"))
    out: dict = {"restart": res, "restarted_ok": ok, "elapsed_s": round(time.time() - t0, 1)}
    if not ok:
        return out
    ha2 = Ha(cfg, port)
    after = _snapshot(ha2)
    for p in picks:
        s = ha2.state(p["entity_id"])
        p["after_restart"] = s["state"] if s else None
        p["restored"] = (p["after_restart"] == p["set_to"]) if p["domain"] != "timer" else (p["after_restart"] in ("active", "paused", "idle"))
    out["helpers"] = picks
    diffs = defaultdict(list)
    for eid in sorted(before.keys() | after.keys()):
        b, a = before.get(eid), after.get(eid)
        if b is None or a is None:
            diffs["appeared" if b is None else "vanished"].append(eid)
        elif b["state"] != a["state"]:
            kind = "to_unavailable" if a["state"] == "unavailable" else "from_unavailable" if b["state"] == "unavailable" else "state_changed"
            diffs[kind].append(f"{eid}: {b['state'][:30]} -> {a['state'][:30]}")
    out["diff"] = {k: v[:80] for k, v in diffs.items()}
    out["diff_counts"] = {k: len(v) for k, v in diffs.items()}
    out["entities_before"], out["entities_after"] = len(before), len(after)
    return out


# -- markdown ------------------------------------------------------------------------------------------------------------------
def render_markdown(d: dict, restart: dict | None = None) -> str:
    m = d["manifest"]
    L: list[str] = []
    A = L.append
    A(f"# Load report: {d['label']} (SIMULATED: a real Home Assistant {d['ha']}, loopback, synthetic data)")
    A("")
    A(f"- source: `{m['src']}`; commit/info: {json.dumps(d.get('src_info') or {})}")
    A(f"- packages loaded: {len(m['packages'])}; excluded: {', '.join(m['excluded']) or 'none'}; digest `{m['packages_digest_sha256'][:16]}`")
    A(f"- dongle simulator: {'yes, scenario ' + str(m['sim_scenario']) if m['sim'] else 'NO (every dongle entity is absent: availability findings below are expected for those)'}; dashboards hosted: {m['dashboards'] or 'no'}")
    A(f"- state machine: {d['entities']} entities; entity registry: {d['registry']} entries; declared by the packages: {d['declared']} (+{len(d['declared_unnamed'])} unnamed template/automation entries)")
    A("")
    g = d.get("isolation_guard_refusals") or []
    A(f"- isolation guard: {len(g)} distinct outbound attempt(s) refused inside the process" + (": " + "; ".join(g[:8]) if g else " (none seen)"))
    A("")
    A("## Log findings (WARNING and above, deduplicated, classified)")
    A("")
    A("counts: " + (", ".join(f"{k}: {v}" for k, v in d["log_counts"].items()) or "none"))
    A("")
    order = {"UNCLASSIFIED": 0, "OURS": 1, "HARNESS": 2, "ENVIRONMENT": 3, "HA_NOISE": 4}
    A("| class | rule | level | n | logger | message |")
    A("|---|---|---|---|---|---|")
    for e in sorted(d["log_distinct"], key=lambda e: (order.get(e["class"], 9), e["level"] != "ERROR", -e["count"])):
        msg = e["msg"].replace("|", "/").replace("\n", " ")[:230]
        if len(e.get("entities", [])) > 1:
            msg += f" [{len(e['entities'])} entities, e.g. {', '.join(e['entities'][:4])}]"
        A(f"| {e['class']} | {e['rule']} | {e['level']} | {e['count']} | {e['logger'][-38:]} | {msg} |")
    A("")
    A(f"## Scripts and automations disabled by validation ({len(d['disabled_by_validation'])})")
    A("")
    for x in d["disabled_by_validation"]:
        A(f"- {x['kind']} '{x['alias']}' failed to set up {x['part']}: {x['reason']}")
    if not d["disabled_by_validation"]:
        A("- none logged")
    A("")
    A(f"## Invalid configuration records ({len(d['invalid_config_records'])})")
    A("")
    for x in d["invalid_config_records"][:40]:
        A(f"- {x['level']} [{x['logger'][-30:]}] {x['msg'][:300]}")
    A("")
    A(f"## Template errors and warnings ({len(d['template_errors'])})")
    A("")
    cnt = Counter(normalise_msg(x["msg"]) for x in d["template_errors"])
    for k, n in cnt.most_common(40):
        A(f"- x{n}: {k}")
    A("")
    A("## Declared versus held")
    A("")
    A(f"- declared but NOT in the state machine: {len(d['declared_missing_from_state_machine'])}")
    for x in d["declared_missing_from_state_machine"][:60]:
        A(f"  - `{x['entity_id']}` ({x['kind']}, {x['file']}){' [in registry only]' if x['in_registry'] else ''}")
    A(f"- declared and `unavailable` now: {len(d['declared_unavailable'])}")
    for x in d["declared_unavailable"][:60]:
        A(f"  - `{x['entity_id']}` ({x['kind']}, {x['file']}){' [restored placeholder]' if x['restored'] else ''}")
    A(f"- declared and `unknown` now: {len(d['declared_unknown'])} (listed in the JSON)")
    A(f"- helpers/scripts/automations in the state machine that the packages do not declare: {len(d['state_machine_extra_helpers'])}")
    A("")
    A("states by domain (ok/unknown/unavailable): " + "; ".join(f"{k} {v.get('ok', 0)}/{v.get('unknown', 0)}/{v.get('unavailable', 0)}" for k, v in d["by_domain"].items()))
    A("")
    if restart:
        A("## Restart behaviour")
        A("")
        if not restart.get("restarted_ok"):
            A(f"- the restart did NOT come back: {json.dumps(restart.get('restart'))[:400]}")
        else:
            A(f"- stop and start: {restart['elapsed_s']} s; entities before {restart['entities_before']}, after {restart['entities_after']}; differences {restart['diff_counts']}")
            A("")
            A("| helper | set to | after restart | restored |")
            A("|---|---|---|---|")
            for p in restart["helpers"]:
                A(f"| `{p['entity_id']}` | {p.get('set_to')} | {p.get('after_restart')} | {p.get('restored')} |")
            for k, v in restart["diff"].items():
                A("")
                A(f"{k} ({restart['diff_counts'][k]}):")
                for x in v[:25]:
                    A(f"- {x}")
    return "\n".join(L) + "\n"


def normalise_msg(msg: str) -> str:
    return logs.normalise(msg)[:200]


def write_report(d: dict, outdir: str | Path, label: str, restart: dict | None = None) -> list[str]:
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"LOAD_{label}.md").write_text(render_markdown(d, restart), encoding="utf-8")
    (out / f"LOAD_{label}.json").write_text(json.dumps({"load": d, "restart": restart}, indent=1, default=str), encoding="utf-8")
    return [str(out / f"LOAD_{label}.md"), str(out / f"LOAD_{label}.json")]
