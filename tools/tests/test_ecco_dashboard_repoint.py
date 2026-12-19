#!/usr/bin/env python3
"""Regression suite: tools/ecco_dashboard_repoint.py (HA8, review VH3-02), the local script that re-points one dashboard's site-layer policy entry to another dashboard file.

The Production dashboard carries the installed Overview's Real House card block, so the Overview's policy entry has to protect that card at its pointer in the Production file too, BEFORE
the Production file is on the host (a policy that names an absent file blocks every gated deploy). Fictional data only; nothing here is a real card, host or site value. Proved:

  [1] the whole chain on a fictional pair of files: make-policy for the "Overview", repoint to the "Production" file, apply writes the site layer into a generic render, verify-live passes on
      the applied render (the file carries the site's block) and is BLOCKED (exit 3) on the generic render (it carries the generic block), the guard's check blocks the generic candidate
  [2] the result: every original entry is unchanged, the gate is unchanged, the new entry has the new destination, the re-pointed protect pointer with the SAME sha256, every overlay pointer
      re-pointed with the SAME value, the required resources copied; the output is valid under the guard's own rules; the input file is not touched
  [3] refusals (nothing written): no entry for the source destination, an entry for the target already (also one that differs only in letter case), an entry that protects two pointers, a
      target pointer that is empty or malformed, an invalid or unreadable policy, an existing --out, usage errors that echo no argument value
  [4] privacy: no overlay value, no card type and no hash appears in any output of the script
  [2b] the main page (18 Dec 2026): the Production file's card is in its FIRST view at /views/0/sections/1/cards/0 (the real file's pointer); the same chain proves apply, verify-live PASS on the
      applied render and BLOCKED on the generic render at that pointer, and that the Overview's entry (the card at the same pointer of the legacy file) and the Production entry coexist
  [5] static: standard library plus the guard only, no network or subprocess module, one writer (the guard's write_new that refuses to overwrite)

Test-only, no network. I/O: writes only under a temp dir. Run: python -I -B -X utf8 tools/tests/test_ecco_dashboard_repoint.py
"""

from __future__ import annotations

import ast
import contextlib
import io
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import ecco_dashboard_guard as G  # noqa: E402
import ecco_dashboard_repoint as R  # noqa: E402

FAILURES: list[str] = []
TMP = Path(tempfile.mkdtemp(prefix="ha8repoint_"))
D_PRO = "/config/ecco/dashboards/ecco_pro.yaml"
D_PROD = "/config/ecco/dashboards/ecco_production.yaml"
GENERIC_TYPE, SITE_TYPE = "custom:example-3d-card", "custom:example-site-card"
GENERIC_PACK, SITE_PACK = "/local/generic/scenes/", "/local/example-site/scenes/"
SITE_VARIANT = "example-variant-7"
GATE = "EXAMPLE_REPOINT_GATE"
RESOURCE = "/local/example-site/loader.js"


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


def run(main, argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        try:
            code = main(argv)
        except SystemExit as ex:
            code = int(ex.code or 0)
    return code, buf.getvalue()


def w(name: str, text: str) -> str:
    p = TMP / name
    p.write_bytes(text.encode("utf-8"))
    return str(p)


def first(out: str) -> str:
    return out.splitlines()[0] if out.strip() else ""


CARD = f"""          - type: {{type}}
            title: Flow
            scene:
              pack: {{pack}}
              crossfade_ms: 900
{{extra}}"""


def card(kind: str) -> str:
    if kind == "site":
        return CARD.format(type=SITE_TYPE, pack=SITE_PACK, extra=f"              variant: {SITE_VARIANT}\n")
    return CARD.format(type=GENERIC_TYPE, pack=GENERIC_PACK, extra="")


def legacy(kind: str) -> str:
    return ("title: Legacy\nviews:\n  - title: Overview\n    sections:\n      - type: grid\n        cards:\n          - type: markdown\n            content: first\n"
            "      - type: grid\n        cards:\n" + card(kind) + "          - type: markdown\n            content: after\n")


def production(kind: str) -> str:
    views = "".join(f"  - title: View {i}\n    sections:\n      - type: grid\n        cards:\n          - type: markdown\n            content: v{i}\n" for i in range(2))
    return "title: Production\nviews:\n" + views + "  - title: Real House\n    sections:\n      - type: grid\n        cards:\n" + card(kind)


OLD_PTR, NEW_PTR = "/views/0/sections/1/cards/0", "/views/2/sections/0/cards/0"

print("[1] the chain: make-policy for the Overview, repoint, apply to the generic Production render, verify-live")
base_pro, live_pro = w("pro.base", legacy("generic")), w("pro.live", legacy("site"))
pol1 = str(TMP / "pol1.json")
code, out = run(G.main, ["make-policy", "--gate", GATE, "--destination", D_PRO, "--base", base_pro, "--live", live_pro, "--pointer", OLD_PTR, "--require-resource", RESOURCE, "--out", pol1])
check("make-policy builds the Overview's entry from the fictional pair", code == 0 and Path(pol1).exists(), out[:200])
pol2 = str(TMP / "pol2.json")
code, out = run(R.main, ["--policy", pol1, "--from-destination", D_PRO, "--to-destination", D_PROD, "--to-pointer", NEW_PTR, "--out", pol2])
check("the repoint script writes the merged policy (exit 0, one OK line)", code == 0 and Path(pol2).exists() and first(out).startswith("REPOINT: OK ") and len(out.strip().splitlines()) == 1, out[:300])
prod_generic = w("prod.generic", production("generic"))
prod_applied = str(TMP / "prod.applied")
code, out = run(G.main, ["apply", "--policy", pol2, "--destination", D_PROD, "--candidate", prod_generic, "--out", prod_applied])
check("apply writes the site layer into the generic Production render (the protect hash matches: the two cards are the same block)", code == 0 and Path(prod_applied).exists(), out[:300])
applied_text = Path(prod_applied).read_text(encoding="utf-8")
check("the applied file carries the site's card (type, pack, variant) and no generic card type or pack", SITE_TYPE in applied_text and SITE_PACK in applied_text and SITE_VARIANT in applied_text and GENERIC_TYPE not in applied_text and GENERIC_PACK not in applied_text)
code, out = run(G.main, ["verify-live", "--policy", pol2, "--destination", D_PROD, "--live", prod_applied])
check("verify-live PASSES on the applied render: the file carries the personalised block", code == 0 and first(out) == f"{GATE}: PASS", out[:200])
code, out = run(G.main, ["verify-live", "--policy", pol2, "--destination", D_PROD, "--live", prod_generic])
check("verify-live is BLOCKED (exit 3) on the generic render: it carries the generic block", code == 3 and first(out) == f"{GATE}: BLOCKED" and "differs from the site policy" in out, out[:300])
code, out = run(G.main, ["check", "--destination", D_PROD, "--live", prod_applied, "--candidate", prod_generic, "--policy", pol2])
check("check BLOCKS the generic render over the applied file (the candidate removes the protected layer)", code == 3 and first(out) == f"{GATE}: BLOCKED", out[:300])
res_f = w("resources.json", json.dumps({"data": {"items": [{"id": "r1", "url": RESOURCE, "type": "module"}]}}))
code, out = run(G.main, ["check", "--destination", D_PROD, "--live", prod_applied, "--candidate", prod_applied, "--policy", pol2, "--resources", res_f])
check("check passes the applied file over itself under the site's gate, with the Overview's required resource registered (R3 carried over)", code == 0 and first(out) == f"{GATE}: PASS", out[:300])
code, out = run(G.main, ["check", "--destination", D_PROD, "--live", prod_applied, "--candidate", prod_applied, "--policy", pol2])
check("... and BLOCKED without the resource list (the requirement was copied)", code == 3 and first(out) == f"{GATE}: BLOCKED", out[:300])
code, out = run(G.main, ["classify", "--destination", D_PROD, "--policy", pol2])
check("classify lists both destinations of the merged policy", code == 0 and f"policy destination: {D_PRO}" in out and f"policy destination: {D_PROD}" in out and "policy destinations: 2" in out, out[:300])

print("[2] the result file")
src = json.loads(Path(pol1).read_text(encoding="utf-8"))
res = json.loads(Path(pol2).read_text(encoding="utf-8"))
check("the gate and the schema are unchanged and the first entry is exactly the original", res["gate"] == src["gate"] == GATE and res["schema"] == src["schema"] and res["dashboards"][0] == src["dashboards"][0])
new = res["dashboards"][1]
old = src["dashboards"][0]
check("the new entry has the new destination, the re-pointed protect pointer and the SAME sha256", new["destination"] == D_PROD and new["protect"] == [{"pointer": NEW_PTR, "sha256": old["protect"][0]["sha256"]}])
check("every overlay pointer is re-pointed under the new card pointer, with the same value, in the same order",
      [o["value"] for o in new["overlay"]] == [o["value"] for o in old["overlay"]] and [o["pointer"] for o in new["overlay"]] == [o["pointer"].replace(OLD_PTR, NEW_PTR, 1) for o in old["overlay"]] and len(new["overlay"]) == 3 and all(o["pointer"].startswith(NEW_PTR + "/") for o in new["overlay"]))
check("the required resources are copied", new.get("require_resources") == old.get("require_resources") == [{"url": RESOURCE}])
check("the result is valid under the guard's own rules", G.load_policy(pol2) is not None)
check("the input policy file was not touched", json.loads(Path(pol1).read_text(encoding="utf-8")) == src)

print("[2b] the main page: the card at /views/0/sections/1/cards/0 of the Production file")
MAIN_PTR = "/views/0/sections/1/cards/0"


def production_main(kind: str) -> str:
    """A fictional Production file as it is now: the strip, then the house card in the SECOND section of the FIRST view, then the column; six more views."""
    first = ("title: Production\nviews:\n  - title: Overview\n    sections:\n      - type: grid\n        cards:\n          - type: markdown\n            content: strip\n"
             "      - type: grid\n        cards:\n" + card(kind) + "      - type: grid\n        cards:\n          - type: markdown\n            content: column\n")
    rest = "".join(f"  - title: View {i}\n    sections:\n      - type: grid\n        cards:\n          - type: markdown\n            content: v{i}\n" for i in range(1, 7))
    return first + rest


pol3 = str(TMP / "pol3.json")
code, out = run(R.main, ["--policy", pol1, "--from-destination", D_PRO, "--to-destination", D_PROD, "--to-pointer", MAIN_PTR, "--out", pol3])
check("the repoint script accepts the main page pointer (the same pointer as the fictional Overview's: the entries are per destination)", code == 0 and first(out).startswith("REPOINT: OK ") and Path(pol3).exists(), out[:300])
res3 = json.loads(Path(pol3).read_text(encoding="utf-8"))
new3 = res3["dashboards"][1]
check("its protect pointer is the main page pointer with the SAME sha256, every overlay pointer is under it, and the first entry is unchanged",
      new3["destination"] == D_PROD and new3["protect"] == [{"pointer": MAIN_PTR, "sha256": src["dashboards"][0]["protect"][0]["sha256"]}] and all(o["pointer"].startswith(MAIN_PTR + "/") for o in new3["overlay"])
      and res3["dashboards"][0] == src["dashboards"][0])
main_generic = w("main.generic", production_main("generic"))
main_applied = str(TMP / "main.applied")
code, out = run(G.main, ["apply", "--policy", pol3, "--destination", D_PROD, "--candidate", main_generic, "--out", main_applied])
check("apply writes the site layer into the generic main page render (the protect hash matches)", code == 0 and Path(main_applied).exists(), out[:300])
main_applied_text = Path(main_applied).read_text(encoding="utf-8")
check("the applied file carries the site's card (type, pack, variant) and no generic card type or pack", SITE_TYPE in main_applied_text and SITE_PACK in main_applied_text and SITE_VARIANT in main_applied_text and GENERIC_TYPE not in main_applied_text and GENERIC_PACK not in main_applied_text)
code, out = run(G.main, ["verify-live", "--policy", pol3, "--destination", D_PROD, "--live", main_applied])
check("verify-live PASSES on the applied main page render", code == 0 and first(out) == f"{GATE}: PASS", out[:200])
code, out = run(G.main, ["verify-live", "--policy", pol3, "--destination", D_PROD, "--live", main_generic])
check("verify-live is BLOCKED (exit 3) on the generic main page render: the generic card at the new pointer never passes", code == 3 and first(out) == f"{GATE}: BLOCKED" and "differs from the site policy" in out, out[:300])
check("... and no overlay value or card type is printed", not any(v in out for v in (SITE_TYPE, SITE_PACK, SITE_VARIANT)))
code, out = run(G.main, ["verify-live", "--policy", pol3, "--destination", D_PROD, "--live", w("main.oldlayout", production("site"))])
check("verify-live is BLOCKED on a file whose card is still at the OLD place (an eighth view): the policy and the file move as a pair", code == 3 and first(out) == f"{GATE}: BLOCKED", out[:300])
code, out = run(R.main, ["--policy", pol3, "--from-destination", D_PRO, "--to-destination", D_PROD, "--to-pointer", OLD_PTR, "--out", str(TMP / "r11.json")])
check("the repoint script refuses to re-point a policy that already has the Production entry (it never edits an entry in place: build the new policy from the Overview-only policy) and wrote nothing",
      code == 3 and first(out).startswith("REPOINT: REFUSED") and "already has an entry" in out and not (TMP / "r11.json").exists(), out[:200])

print("[3] refusals write nothing")
def refused(name: str, argv, code_expected: int, text: str | None = None):
    code, out = run(R.main, argv)
    check(name, code == code_expected and first(out).startswith("REPOINT: REFUSED") and (text is None or text in out), f"{code} {out[:200]}")
    return out


def args(policy=pol1, src_d=D_PRO, dst_d=D_PROD, ptr=NEW_PTR, out_name="r.json"):
    return ["--policy", policy, "--from-destination", src_d, "--to-destination", dst_d, "--to-pointer", ptr, "--out", str(TMP / out_name)]


refused("no entry for the source destination", args(src_d="/config/ecco/dashboards/other.yaml", out_name="r1.json"), 3, "no entry")
refused("an entry for the target already (merged policy as input)", args(policy=pol2, out_name="r2.json"), 3, "already has an entry")
refused("an entry that differs only in letter case counts as present", args(policy=pol2, dst_d="/config/ecco/dashboards/ECCO_production.yaml", out_name="r3.json"), 3, "already has an entry")
refused("an empty target pointer", args(ptr="", out_name="r4.json"), 3, "whole document")
refused("a malformed target pointer", args(ptr="views/2", out_name="r5.json"), 2)
refused("a target destination that is not a host path", args(dst_d="ecco_production.yaml", out_name="r6.json"), 2)
two = json.loads(json.dumps(src))
two["dashboards"][0]["protect"].append({"pointer": "/views/0/sections/0/cards/0", "sha256": "a" * 64})
refused("an entry that protects two pointers", args(policy=w("two.json", json.dumps(two)), out_name="r7.json"), 3, "exactly one pointer")
refused("a policy that is not valid JSON", args(policy=w("bad.json", "{not json"), out_name="r8.json"), 2)
refused("a policy that fails the guard's rules (unknown schema)", args(policy=w("schema.json", json.dumps({**src, "schema": "other/1"})), out_name="r9.json"), 2)
refused("a policy that does not exist", args(policy=str(TMP / "none.json"), out_name="r10.json"), 2)
code, out = run(R.main, args(out_name="pol2.json")[:-1] + [pol2])
check("an existing --out is never overwritten (exit 2) and is unchanged", code == 2 and first(out).startswith("REPOINT: REFUSED") and json.loads(Path(pol2).read_text(encoding="utf-8")) == res, out[:200])
check("no refusal wrote an output file", not any((TMP / f"r{i}.json").exists() for i in range(1, 11)))
for argv in (["--policy"], ["--bogus", SITE_VARIANT], [], ["--policy", pol1, "--from-destination", D_PRO, "--to-destination", D_PROD, "--to-pointer", NEW_PTR, "--out", str(TMP / "u.json"), SITE_PACK]):
    code, out = run(R.main, argv)
    check(f"a usage error is refused (exit 2) and echoes no argument value: {argv[:2]}", code == 2 and first(out).startswith("REPOINT: REFUSED usage error") and SITE_VARIANT not in out and SITE_PACK not in out and not (TMP / "u.json").exists(), out[:200])

print("[4] privacy: no value, type or hash in any output")
outs = []
for argv in (args(out_name="p1.json"), args(src_d="/config/ecco/dashboards/other.yaml", out_name="p2.json"), args(policy=pol2, out_name="p3.json"), args(policy=w("bad2.json", "{" + SITE_PACK), out_name="p4.json")):
    outs.append(run(R.main, argv)[1])
joined = "\n".join(outs)
check("no overlay value, card type, resource or sha256 of the policy appears in any output", not any(v in joined for v in (SITE_TYPE, SITE_PACK, SITE_VARIANT, RESOURCE, old["protect"][0]["sha256"], old["protect"][0]["sha256"][:12])))

print("[5] static")
text = (ROOT / "tools" / "ecco_dashboard_repoint.py").read_text(encoding="utf-8")
tree = ast.parse(text)
imports = sorted({(n.module or "").split(".")[0] if isinstance(n, ast.ImportFrom) else a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom)) for a in (n.names if isinstance(n, ast.Import) else [None])})
check("standard library and the guard only", set(imports) <= {"__future__", "argparse", "copy", "json", "sys", "pathlib", "ecco_dashboard_guard"}, str(imports))
code_only = re.sub(r'""".*?"""', "", text, flags=re.S)
check("no network, subprocess, shell or environment access", not re.search(r"\b(socket|urllib|http|requests|subprocess|os\.system|os\.environ|ssh|scp|curl)\b", code_only))
check("exactly one writer, the guard's write_new (it refuses to overwrite); no open(..., 'w'), no write_text, no write_bytes",
      code_only.count("G.write_new(") == 1 and not re.search(r"open\([^)]*[\"'][wax]b?[\"']|\.write_text\(|\.write_bytes\(", code_only))
check("the script does not edit the guard: the guard has no import of it", "ecco_dashboard_repoint" not in (ROOT / "tools" / "ecco_dashboard_guard.py").read_text(encoding="utf-8"))

shutil.rmtree(TMP, ignore_errors=True)
print()
if FAILURES:
    print(f"{len(FAILURES)} FAILED:")
    for f in FAILURES:
        print("  -", f)
    sys.exit(1)
print("All dashboard repoint checks passed (local, fictional data, no host).")
sys.exit(0)
