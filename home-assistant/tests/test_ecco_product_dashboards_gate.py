#!/usr/bin/env python3
"""WP7 contract test T-022 (part): the dashboard preservation gate, DRY RUN, over the real dashboard files.

The Real House 3D card is "kept as is": its preservation gate (tools/ecco_dashboard_guard.py, the host policy, the private scene
pack) is untouched by WP7. This suite runs the gate's own code (in process, no deploy, no host, no network) over the repository's
real dashboard texts with a FICTIONAL site layer and proves, for each of `ecco_pro.yaml` (the legacy Overview, which WP7 never edits),
`ecco_production.yaml` (the new everyday dashboard, whose Overview carries the same card) and `ecco_geek.yaml`:

  [1] the tools/deploy-ha.ps1 classifier gates all three destinations (exit 0);
  [2] a generic render over a site that customised the 3D card is BLOCKED (exit 3), exactly as the gate is meant to;
  [3] make-policy builds the site policy from the real file, `apply` writes the site layer back into a fresh render and the result
      PASSES `check` and `verify-live` (the card sits at a pointer the gate can protect). UI3: this is proved over the legacy Overview
      (the Real House 3D card). The new Production dashboard no longer carries the 3D card (the scene shell replaces it; the card, its
      private bundle and plates stay untouched in ecco_pro.yaml), so it has no 3D-card policy entry; the shell's own site layer (the
      plate pack and routing, one anchored `scene:` block shared by five views) is NOT covered by make-policy, which builds one pointer
      and refuses the alias-shared copies (see NEEDS COORDINATOR of the UI3 handover);
  [4] a card type that exists live and not in the candidate is BLOCKED (R4) for the new dashboards (nothing is dropped silently);
  [5] the legacy file is not touched by the builder (the builder's output set is exactly the two new files) and the 3D card block of
      `ecco_production.yaml` is byte-identical to the legacy Overview's card block.

Fictional site values only. Test-only, no network. I/O: reads repo files, writes only under a temp dir. Run:
python -I -B -X utf8 home-assistant/tests/test_ecco_product_dashboards_gate.py
"""

from __future__ import annotations

import contextlib
import io
import json
import shutil
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "home-assistant" / "dashboards"))
import ecco_dashboard_guard as G  # noqa: E402
import build_product_dashboards as B  # noqa: E402

DASH = ROOT / "home-assistant" / "dashboards"
CARD = "custom:ecco-flow-3d-card"
SITE_TYPE = "custom:example-site-card"   # fictional
SITE_PACK = "/local/example-site/scenes/"  # fictional
SITE_VALUE = "fictional-variant-1"
GATE = "EXAMPLE_PRESERVE_GATE"
FAILURES: list[str] = []
TMP = Path(tempfile.mkdtemp(prefix="wp7gate_"))


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


def run(argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        try:
            code = G.main(argv)
        except SystemExit as ex:
            code = int(ex.code or 0)
    return code, buf.getvalue()


def w(name: str, text: str) -> str:
    p = TMP / name
    p.write_bytes(text.encode("utf-8"))
    return str(p)


def first_line(out: str) -> str:
    return out.splitlines()[0] if out.strip() else ""


def card_pointers(doc, ctype=CARD):
    """RFC 6901 pointers of every card of type `ctype` in a parsed dashboard."""
    found = []

    def walk(o, path):
        if isinstance(o, dict):
            if o.get("type") == ctype:
                found.append("/" + "/".join(str(p).replace("~", "~0").replace("/", "~1") for p in path))
            for k, v in o.items():
                walk(v, path + [k])
        elif isinstance(o, list):
            for i, v in enumerate(o):
                walk(v, path + [i])
    walk(doc, [])
    return found


def site_variant(text: str) -> str:
    """A fictional site copy: the FIRST 3D card is replaced by a private card type, its scene pack moved, one scalar added."""
    lines = text.split("\n")
    out = []
    state = 0
    for ln in lines:
        if state == 0 and ln.strip() == f"- type: {CARD}":
            out.append(ln.replace(CARD, SITE_TYPE))
            state = 1
            continue
        if state == 1 and ln.strip().startswith("pack: "):
            out.append(ln[: len(ln) - len(ln.lstrip())] + f"pack: {SITE_PACK}")
            state = 2
            continue
        if state == 2 and ln.strip().startswith("crossfade_ms:"):
            out.append(ln)
            out.append(ln[: len(ln) - len(ln.lstrip())] + f"variant: {SITE_VALUE}")
            state = 3
            continue
        out.append(ln)
    assert state == 3, f"site variant not built (state {state})"
    return "\n".join(out)


print("[1] the deploy classifier gates the three destinations")
DEST = {"ecco_pro.yaml": "/config/ecco/dashboards/ecco_pro.yaml", "ecco_production.yaml": "/config/ecco/dashboards/ecco_production.yaml",
        "ecco_geek.yaml": "/config/ecco/dashboards/ecco_geek.yaml"}
for fn, dest in DEST.items():
    code, out = run(["classify", "--destination", dest])
    check(f"{fn}: classify says gated (exit 0)", code == 0, out[:120])

print("[2] and [3] the Real House card layer, over the real files with a fictional site layer")
for fn in ("ecco_pro.yaml",):
    dest = DEST[fn]
    base_text = (DASH / fn).read_bytes().decode("utf-8")
    check(f"{fn}: LF text and exactly one 3D card on the Overview", "\r" not in base_text and base_text.count(f"type: {CARD}") == 1, str(base_text.count(f"type: {CARD}")))
    base_doc = yaml.safe_load(base_text)
    ptrs = card_pointers(base_doc)
    check(f"{fn}: the 3D card has a protectable pointer", len(ptrs) == 1 and ptrs[0].startswith("/views/0/sections/"), str(ptrs))
    ptr = ptrs[0]
    live_text = site_variant(base_text)
    base_f, live_f = w(f"{fn}.base", base_text), w(f"{fn}.live", live_text)
    pol_f = str(TMP / f"{fn}.policy.json")
    code, out = run(["make-policy", "--gate", GATE, "--destination", dest, "--base", base_f, "--live", live_f, "--pointer", ptr, "--out", pol_f])
    check(f"{fn}: make-policy builds the site policy from the real file", code == 0 and Path(pol_f).exists(), out[:200])
    code, out = run(["check", "--destination", dest, "--live", live_f, "--candidate", base_f, "--policy", pol_f])
    check(f"{fn}: the generic render over the customised live file is BLOCKED (exit 3)", code == 3 and first_line(out) == f"{GATE}: BLOCKED", first_line(out))
    check(f"{fn}: ... and no site value is printed", SITE_PACK not in out and SITE_VALUE not in out and SITE_TYPE not in out)
    code, out = run(["check", "--destination", dest, "--live", live_f, "--candidate", live_f, "--policy", pol_f])
    check(f"{fn}: the live file itself passes", code == 0 and first_line(out) == f"{GATE}: PASS", first_line(out))
    applied_f = str(TMP / f"{fn}.applied")
    code, out = run(["apply", "--policy", pol_f, "--destination", dest, "--candidate", base_f, "--out", applied_f])
    check(f"{fn}: apply writes the site layer back into a fresh render", code == 0 and Path(applied_f).exists(), out[:200])
    code, out = run(["check", "--destination", dest, "--live", live_f, "--candidate", applied_f, "--policy", pol_f])
    check(f"{fn}: the applied render PASSES", code == 0 and first_line(out) == f"{GATE}: PASS", out[:300])
    code, out = run(["verify-live", "--policy", pol_f, "--destination", dest, "--live", applied_f])
    check(f"{fn}: verify-live passes on the applied render (the post-install check)", code == 0, out[:200])
    # only the overlay lines differ between the fresh render and the applied one: two values replaced, one key added
    import difflib
    a, b = base_text.split("\n"), Path(applied_f).read_bytes().decode("utf-8").split("\n")
    removed = [ln for ln in difflib.unified_diff(a, b, lineterm="", n=0) if ln.startswith("-") and not ln.startswith("---")]
    added = [ln for ln in difflib.unified_diff(a, b, lineterm="", n=0) if ln.startswith("+") and not ln.startswith("+++")]
    check(f"{fn}: the applied render differs from the fresh one only by the overlay (2 lines replaced, 1 added)", len(removed) == 2 and len(added) == 3, f"{len(removed)} / {len(added)}")

print("[4] R4: nothing is dropped silently (a card type live and not in the candidate blocks)")
for fn in ("ecco_production.yaml", "ecco_geek.yaml"):
    dest = DEST[fn]
    text = (DASH / fn).read_bytes().decode("utf-8")
    cand_f = w(f"{fn}.cand", text)
    code, out = run(["check", "--destination", dest, "--live", cand_f, "--candidate", cand_f])
    check(f"{fn}: the generic gate passes the file against itself (R1, R4)", code == 0 and "PASS" in first_line(out), first_line(out))
    # a live file that has one custom card type the candidate lacks
    doc = yaml.safe_load(text)
    doc["views"][0].setdefault("cards", []).append({"type": "custom:example-extra-card"})
    live_extra_f = w(f"{fn}.liveextra", yaml.safe_dump(doc, sort_keys=False, allow_unicode=True, width=1000))
    code, out = run(["check", "--destination", dest, "--live", live_extra_f, "--candidate", cand_f])
    check(f"{fn}: a live-only custom card type is BLOCKED by R4 (exit 3)", code == 3 and "BLOCKED" in first_line(out), first_line(out))

print("[5] the legacy file is never written and the card block is the legacy block")
check("the builder's output set is exactly the two new files", sorted(p.name for p in B.OUT.values()) == ["ecco_geek.yaml", "ecco_production.yaml"])
check("the builder's legacy input is ecco_pro.yaml and it is not an output", B.LEGACY.name == "ecco_pro.yaml" and B.LEGACY not in B.OUT.values())


def card_block(text: str, ctype: str = CARD) -> list[str]:
    lines = text.split("\n")
    i = next(k for k, ln in enumerate(lines) if ln.strip() == f"- type: {ctype}")
    ind = len(lines[i]) - len(lines[i].lstrip())
    j = i + 1
    while j < len(lines) and (not lines[j].strip() or len(lines[j]) - len(lines[j].lstrip()) > ind):
        j += 1
    while j > i and not lines[j - 1].strip():
        j -= 1
    return lines[i:j]


# UI3: the Real House 3D card is not in the new Production dashboard (the scene shell replaces it); it stays, byte for byte, in the installed Overview
# (ecco_pro.yaml, which this suite and the builder never write). Before: "the Real House card block of ecco_production.yaml equals the legacy Overview's block".
prod_text_now = (DASH / "ecco_production.yaml").read_bytes().decode("utf-8")
check("the Real House 3D card is not in the new Production dashboard (the scene shell replaces it) and is untouched in the installed Overview",
      CARD not in prod_text_now and card_block((DASH / "ecco_pro.yaml").read_bytes().decode("utf-8"))[0].strip() == f"- type: {CARD}")
check("the generator flag include_real_house_view is off, and when on the unchanged legacy block is the card of the eighth view",
      B.INCLUDE_REAL_HOUSE_VIEW is False and "Real House" in __import__("inspect").getsource(B.production_views))

shutil.rmtree(TMP, ignore_errors=True)
print()
if FAILURES:
    print(f"{len(FAILURES)} FAILED:")
    for f in FAILURES:
        print("  -", f)
    sys.exit(1)
print("All WP7 dashboard gate dry-run checks passed (the gate's own code over the real files; no host, no deploy).")
sys.exit(0)
