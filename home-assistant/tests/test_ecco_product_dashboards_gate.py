#!/usr/bin/env python3
"""WP7 contract test T-022 (part): the dashboard preservation gate, DRY RUN, over the real dashboard files.

The Real House 3D card is "kept as is": its preservation gate (tools/ecco_dashboard_guard.py, the host policy, the private scene
pack) is untouched by WP7. This suite runs the gate's own code (in process, no deploy, no host, no network) over the repository's
real dashboard texts with a FICTIONAL site layer and proves, for each of `ecco_pro.yaml` (the legacy Overview, which WP7 never edits),
`ecco_production.yaml` (the new everyday dashboard, whose first view, the main page, carries the same card block as the Overview) and `ecco_geek.yaml`:

  [1] the tools/deploy-ha.ps1 classifier gates all three destinations (exit 0);
  [2] a generic render over a site that customised the 3D card is BLOCKED (exit 3), exactly as the gate is meant to;
  [3] make-policy builds the site policy from the real file, `apply` writes the site layer back into a fresh render and the result
      PASSES `check` and `verify-live` (the card sits at a pointer the gate can protect). Proved over the legacy Overview (the Real House
      3D card) AND, since the owner's final dashboard decisions of 16 and 18 Dec 2026 (HA7 and the main page), over ecco_production.yaml, whose
      first view carries the same card block (at /views/0/sections/1/cards/0): its ONE policy entry is built from the Overview's the same way and
      applied to the render before the first deploy. The
      shell's own site layer (the plate pack and routing, one anchored `scene:` block shared by five views) is NOT covered by make-policy,
      which builds one pointer and refuses the alias-shared copies (see NEEDS COORDINATOR of the UI3 handover);
  [4] a card type that exists live and not in the candidate is BLOCKED (R4) for the new dashboards (nothing is dropped silently);
  [5] the legacy file is not touched by the builder (the builder's output set is exactly the two new files) and the 3D card block of
      `ecco_production.yaml` (its first view, the main page) is byte-identical to the legacy Overview's card block.
  [6] (HA8, review VH3-02) the FIRST deploy of the Production file, which is ABSENT on the host: the policy entry for it, built from the Overview's
      entry by tools/ecco_dashboard_repoint.py, applied to the render, and the order in which they may meet the host. Run through the REAL deploy module
      (tools/EccoDeploy.psm1, Invoke-EccoDashboardPreservationGate, over a fictional host: files behind an injected reader, no ssh) when PowerShell is
      present: with the Production entry already in the host policy and the file absent, the gate BLOCKS the Production deploy AND the Overview deploy;
      with the entry not yet there it PASSES the applied render as a new file under the default gate, and it passes the GENERIC render just the same (the
      gate cannot tell them apart), so the check that proves the uploaded file carries the site's block is `verify-live` with the re-pointed policy:
      PASS on the applied render, BLOCKED on the generic one; once the file is on the host and the entry is added, the gate protects it under the site's gate.

Fictional site values only. Test-only, no network. I/O: reads repo files, writes only under a temp dir. Run:
python -I -B -X utf8 home-assistant/tests/test_ecco_product_dashboards_gate.py
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "home-assistant" / "dashboards"))
import ecco_dashboard_guard as G  # noqa: E402
import ecco_dashboard_repoint as RP  # noqa: E402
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
# the pointer prefix of the card's view: the Overview is the first view of the legacy file; the Production file carries the card in its FIRST view too, the main page (18 Dec 2026; it was the eighth view, Real House, before)
CARD_VIEW = {"ecco_pro.yaml": "/views/0/sections/", "ecco_production.yaml": "/views/0/sections/"}
for fn in ("ecco_pro.yaml", "ecco_production.yaml"):
    dest = DEST[fn]
    base_text = (DASH / fn).read_bytes().decode("utf-8")
    check(f"{fn}: LF text and exactly one 3D card ({'the Overview' if fn == 'ecco_pro.yaml' else 'the main page'})", "\r" not in base_text and base_text.count(f"type: {CARD}") == 1, str(base_text.count(f"type: {CARD}")))
    base_doc = yaml.safe_load(base_text)
    ptrs = card_pointers(base_doc)
    check(f"{fn}: the 3D card has a protectable pointer", len(ptrs) == 1 and ptrs[0].startswith(CARD_VIEW[fn]), str(ptrs))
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


# HA7 (owner's final dashboard decision of 16 Dec 2026): the Real House 3D card is the EIGHTH Production view. Its block is the installed Overview's block, byte for byte (the same
# extraction as the preservation record: from the card's `- type:` line over every deeper line, trailing blank lines dropped); the Overview file itself is untouched by the builder.
prod_text_now = (DASH / "ecco_production.yaml").read_bytes().decode("utf-8")
pro_text_now = (DASH / "ecco_pro.yaml").read_bytes().decode("utf-8")
check("the Real House 3D card block of the Overview is a real card block (it starts at its type line)", card_block(pro_text_now)[0].strip() == f"- type: {CARD}" and len(card_block(pro_text_now)) > 100, str(len(card_block(pro_text_now))))
check("the Real House 3D card block of ecco_production.yaml (its main page) equals the Overview's block, line for line", card_block(prod_text_now) == card_block(pro_text_now), f"{len(card_block(prod_text_now))} vs {len(card_block(pro_text_now))} lines")
prod_doc_now = yaml.safe_load(prod_text_now)
pro_doc_now = yaml.safe_load(pro_text_now)
prod_card = prod_doc_now["views"][0]["sections"][1]["cards"][0]
pro_card = pro_doc_now["views"][0]["sections"][2]["cards"][0]
check("... and parsed, the two cards are equal, the card is in the FIRST view (path ecco-overview), and the file has seven views, none of them Real House", prod_card == pro_card and prod_card["type"] == CARD
      and prod_doc_now["views"][0]["path"] == "ecco-overview" and len(prod_doc_now["views"]) == 7 and not [v for v in prod_doc_now["views"] if v["title"] == "Real House" or v["path"] == "ecco-real-house"], str([v["title"] for v in prod_doc_now["views"]]))
check("the Real House card is in the Production file ONCE, and the generic scene shell is no longer on the main page (the strip, the house and the column of three cards in two one-column sections are)",
      prod_text_now.count(f"type: {CARD}") == 1 and card_pointers(prod_doc_now) == [B.REAL_HOUSE_POINTER] and "custom:ecco-scene-shell" not in json.dumps(prod_doc_now["views"][0])
      and [[c["type"] for c in s["cards"]] for s in prod_doc_now["views"][0]["sections"]] == [["custom:ecco-status-strip-card"], [CARD], ["custom:ecco-charging-card", "custom:ecco-strategy-card"], ["custom:ecco-controls-card"]])
check("the card is KEPT, not retired, and its place is the builder's named pointer",
      (0, 2, 0) not in B.RETIRED and B.REAL_HOUSE_CARD == (0, 2, 0) and B.REAL_HOUSE_POINTER == "/views/0/sections/1/cards/0" and not hasattr(B, "REAL_HOUSE_VIEW") and not hasattr(B, "INCLUDE_REAL_HOUSE_VIEW"))

print("[6] the first deploy of the Production file (absent on the host): the order, through the real deploy module over a fictional host")
PRO_DEST, PROD_DEST = DEST["ecco_pro.yaml"], DEST["ecco_production.yaml"]
pro_text, prod_text = (DASH / "ecco_pro.yaml").read_bytes().decode("utf-8"), (DASH / "ecco_production.yaml").read_bytes().decode("utf-8")
pro_ptr, prod_ptr = card_pointers(yaml.safe_load(pro_text))[0], card_pointers(yaml.safe_load(prod_text))[0]
pro_live_f, pro_base_f, prod_generic_f = w("six.pro.live", site_variant(pro_text)), w("six.pro.base", pro_text), w("six.prod.generic", prod_text)
pol_pro_f = str(TMP / "six.policy.overview.json")
code, out = run(["make-policy", "--gate", GATE, "--destination", PRO_DEST, "--base", pro_base_f, "--live", pro_live_f, "--pointer", pro_ptr, "--out", pol_pro_f])
check("the Overview's entry is built from the real file (the host already has it)", code == 0, out[:200])
pol_both_f = str(TMP / "six.policy.both.json")
rbuf = io.StringIO()
with contextlib.redirect_stdout(rbuf), contextlib.redirect_stderr(rbuf):
    rcode = RP.main(["--policy", pol_pro_f, "--from-destination", PRO_DEST, "--to-destination", PROD_DEST, "--to-pointer", prod_ptr, "--out", pol_both_f])
check("tools/ecco_dashboard_repoint.py makes the Production entry from the Overview's (the card is at /views/0/sections/1/cards/0 in the Production file: the main page)", rcode == 0 and prod_ptr == "/views/0/sections/1/cards/0" == B.REAL_HOUSE_POINTER and Path(pol_both_f).exists(), rbuf.getvalue()[:200])
prod_applied_f = str(TMP / "six.prod.applied")
code, out = run(["apply", "--policy", pol_both_f, "--destination", PROD_DEST, "--candidate", prod_generic_f, "--out", prod_applied_f])
check("apply writes the site layer into the real generic Production render (the re-pointed protect hash matches: it is the Overview's block)", code == 0 and Path(prod_applied_f).exists(), out[:300])
applied_prod_text = Path(prod_applied_f).read_bytes().decode("utf-8")
check("the applied Production file carries the site's block (private type, plate pack, variant) and not the generic one", SITE_TYPE in applied_prod_text and SITE_PACK in applied_prod_text and SITE_VALUE in applied_prod_text and applied_prod_text.count(f"type: {CARD}") == 0 and prod_text.count(f"type: {CARD}") == 1)
code, out = run(["verify-live", "--policy", pol_both_f, "--destination", PROD_DEST, "--live", prod_applied_f])
check("THE CHECK: verify-live with the re-pointed policy PASSES on the applied file", code == 0 and first_line(out) == f"{GATE}: PASS", out[:200])
code, out = run(["verify-live", "--policy", pol_both_f, "--destination", PROD_DEST, "--live", prod_generic_f])
check("THE CHECK: verify-live BLOCKS the generic render (exit 3): the file carries the public 3D card, not the site's", code == 3 and first_line(out) == f"{GATE}: BLOCKED" and "differs from the site policy" in out, out[:300])
check("... and prints no site value", SITE_PACK not in out and SITE_VALUE not in out and SITE_TYPE not in out)

# The deploy module is Windows PowerShell 5.1 code (tools/tests/Test-EccoDeploy.ps1 is its own local suite): the dry run runs only where that PowerShell is, and says so where it is not.
PS_EXE = (shutil.which("powershell") or shutil.which("powershell.exe")) if os.name == "nt" else None
PS_SCRIPT = r"""param([string]$Config)
$ErrorActionPreference = 'Stop'
$cfg = Get-Content -Raw -LiteralPath $Config | ConvertFrom-Json
Import-Module -Force -Name $cfg.module | Out-Null
$script:fakeHost = @{}
$fakeReader = {
    param($RemotePath, $LocalPath)
    $entry = $script:fakeHost[$RemotePath]
    if ($null -eq $entry) { return 'absent' }
    Copy-Item -LiteralPath $entry -Destination $LocalPath
    return 'present'
}
$results = @()
foreach ($sc in $cfg.scenarios) {
    $script:fakeHost = @{}
    foreach ($p in $sc.host.PSObject.Properties) { if ($p.Value) { $script:fakeHost[$p.Name] = [string]$p.Value } }
    try {
        $r = Invoke-EccoDashboardPreservationGate -SshHost 'fictional-host' -Destination $sc.destination -CandidatePath $sc.candidate -GuardPath $cfg.guard -ResourcesPath '/config/.storage/lovelace_resources' -Python $cfg.python -RemoteFileReader $fakeReader 6>$null
        $results += [pscustomobject]@{ name = $sc.name; threw = $false; message = ''; gate = [string]$r.Gate; line = [string]$r.GateLine; live = [string]$r.LiveState; applies = [bool]$r.Applies }
    } catch {
        $results += [pscustomobject]@{ name = $sc.name; threw = $true; message = [string]$_.Exception.Message; gate = ''; line = ''; live = ''; applies = $false }
    }
}
ConvertTo-Json -InputObject @($results) -Depth 4 -Compress
"""
POLICY_HOST = "/config/ecco/site-local/dashboard-protection.json"
if PS_EXE is None:
    print("  SKIP  the deploy-module dry run: no Windows PowerShell on this machine (the module is Windows PowerShell 5.1 code; run it where tools/tests/Test-EccoDeploy.ps1 can run)")
else:
    # the fictional host files: the Overview's live file (the site's customised card), the applied Production file, the two policies
    hosts = {
        "A": {POLICY_HOST: pol_both_f, PRO_DEST: pro_live_f},                                    # entry present, Production file absent
        "B": {POLICY_HOST: pol_pro_f, PRO_DEST: pro_live_f},                                     # entry not yet there, Production file absent
        "C": {POLICY_HOST: pol_both_f, PRO_DEST: pro_live_f, PROD_DEST: prod_applied_f},         # after the first deploy and the entry
    }
    scenarios = [
        {"name": "A1", "destination": PROD_DEST, "candidate": prod_applied_f, "host": hosts["A"]},
        {"name": "A2", "destination": PRO_DEST, "candidate": pro_live_f, "host": hosts["A"]},
        {"name": "B1", "destination": PROD_DEST, "candidate": prod_applied_f, "host": hosts["B"]},
        {"name": "B2", "destination": PROD_DEST, "candidate": prod_generic_f, "host": hosts["B"]},
        {"name": "B3", "destination": PRO_DEST, "candidate": pro_live_f, "host": hosts["B"]},
        {"name": "C1", "destination": PROD_DEST, "candidate": prod_applied_f, "host": hosts["C"]},
        {"name": "C2", "destination": PROD_DEST, "candidate": prod_generic_f, "host": hosts["C"]},
        {"name": "C3", "destination": PRO_DEST, "candidate": pro_live_f, "host": hosts["C"]},
    ]
    cfg_f, ps_f = TMP / "six.config.json", TMP / "six.gate.ps1"
    cfg_f.write_text(json.dumps({"module": str(ROOT / "tools" / "EccoDeploy.psm1"), "guard": str(ROOT / "tools" / "ecco_dashboard_guard.py"), "python": sys.executable, "scenarios": scenarios}), encoding="utf-8")
    ps_f.write_text(PS_SCRIPT, encoding="utf-8")
    env = dict(os.environ)
    env["TEMP"] = env["TMP"] = str(TMP)
    proc = subprocess.run([PS_EXE, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(ps_f), "-Config", str(cfg_f)], capture_output=True, timeout=600, env=env)
    raw = proc.stdout.decode("utf-8", "replace").strip().splitlines()
    try:
        got = {r["name"]: r for r in json.loads(raw[-1])}
    except Exception:
        got = {}
    check("the deploy-module dry run ran (eight scenarios answered)", len(got) == 8, f"rc={proc.returncode} {proc.stderr.decode('utf-8', 'replace')[:300]} {' '.join(raw)[:300]}")
    g = lambda n: got.get(n, {"threw": None, "message": "", "gate": "", "line": "", "applies": None})  # noqa: E731
    check("A1 ENTRY PRESENT, FILE ABSENT: the Production deploy is BLOCKED (the site policy protects a file that does not exist on the host)", g("A1")["threw"] is True and "BLOCKED" in g("A1")["message"] and "does not exist on the host" in g("A1")["message"], g("A1")["message"][:300])
    check("A2 ... and so is the deploy of the Overview, a different gated dashboard (the policy names the absent Production file): the entry must NOT be added before the first deploy", g("A2")["threw"] is True and "BLOCKED" in g("A2")["message"] and "does not exist on the host" in g("A2")["message"] and "ecco_production.yaml" in g("A2")["message"], g("A2")["message"][:300])
    check("B1 ENTRY NOT YET THERE, the APPLIED render: the gate passes it as a new file under the default gate (nothing on the host to protect)", g("B1")["threw"] is False and g("B1")["gate"] == "DASHBOARD_PRESERVE_GATE" and "PASS (new file" in g("B1")["line"], str(g("B1")))
    check("B2 ... and passes the GENERIC render exactly the same: the gate cannot tell them apart, so the verify-live check above is mandatory before the upload", g("B2")["threw"] is False and g("B2")["gate"] == "DASHBOARD_PRESERVE_GATE" and "PASS (new file" in g("B2")["line"], str(g("B2")))
    check("B3 the Overview deploy still passes under the site's gate while the Production entry is not on the host", g("B3")["threw"] is False and g("B3")["gate"] == GATE and g("B3")["line"] == f"{GATE}: PASS", str(g("B3")))
    check("C1 AFTER the first deploy and the entry: the applied Production render passes under the SITE's gate", g("C1")["threw"] is False and g("C1")["line"] == f"{GATE}: PASS", str(g("C1")))
    check("C2 ... and the generic render is BLOCKED (the candidate removes the protected layer)", g("C2")["threw"] is True and "BLOCKED" in g("C2")["message"] and GATE in g("C2")["message"], g("C2")["message"][:300])
    check("C3 ... and the Overview deploy passes again (both files exist on the host)", g("C3")["threw"] is False and g("C3")["line"] == f"{GATE}: PASS", str(g("C3")))
    check("the dry run printed no site value", all(v not in proc.stdout.decode("utf-8", "replace") for v in (SITE_PACK, SITE_VALUE, SITE_TYPE)))


print("[7] the Production file is ALREADY on the host and protected at the OLD pointer (/views/7/sections/1/cards/0): moving the entry to the main page, with the guard's own commands")
# A FICTIONAL old layout is made from the real new file (the card moved back to an eighth view named Real House), because the real old file is history; the site values are fictional too.
class _NoAlias(yaml.SafeDumper):
    def ignore_aliases(self, data):
        return True
OLD_PTR_PROD = "/views/7/sections/1/cards/0"
new_doc = yaml.safe_load(prod_text_now)
old_doc = json.loads(json.dumps(new_doc))
house_sec = old_doc["views"][0]["sections"].pop(1)
old_doc["views"][0]["sections"].insert(1, {"type": "grid", "column_span": 4, "cards": [{"type": "custom:ecco-scene-shell", "mode": "home", "title": "Tonight at home"}]})
old_doc["views"].append({"title": "Real House", "path": "ecco-real-house", "type": "sections", "sections": [json.loads(json.dumps(old_doc["views"][0]["sections"][0])), house_sec]})
old_generic_text = yaml.dump(old_doc, Dumper=_NoAlias, sort_keys=False, allow_unicode=True, width=1000)
check("the fictional old layout has the card at the old pointer, the new real file has it at the new pointer, and the card subtree is the same in both",
      card_pointers(yaml.safe_load(old_generic_text)) == [OLD_PTR_PROD] and card_pointers(new_doc) == [B.REAL_HOUSE_POINTER] and prod_card == yaml.safe_load(old_generic_text)["views"][7]["sections"][1]["cards"][0])
old_live_text = site_variant(old_generic_text)                       # what the host holds today: the old layout with the site's card
old_generic_f, old_live_f = w("seven.old.generic", old_generic_text), w("seven.old.live", old_live_text)
# the policy on the host today: the Overview's entry and the Production entry at the OLD pointer (made the way README.md "First deploy" made it)
pol_host_f = str(TMP / "seven.policy.host.json")
rbuf = io.StringIO()
with contextlib.redirect_stdout(rbuf), contextlib.redirect_stderr(rbuf):
    rcode = RP.main(["--policy", pol_pro_f, "--from-destination", PRO_DEST, "--to-destination", PROD_DEST, "--to-pointer", OLD_PTR_PROD, "--out", pol_host_f])
check("the host policy today (Overview entry plus the Production entry at the OLD pointer) is made with the repoint script", rcode == 0 and Path(pol_host_f).exists(), rbuf.getvalue()[:200])
code, out = run(["verify-live", "--policy", pol_host_f, "--destination", PROD_DEST, "--live", old_live_f])
check("BASELINE: verify-live of the host's Production file under the host's policy PASSES (the file on the host carries the site's block at the old pointer)", code == 0 and first_line(out) == f"{GATE}: PASS", out[:200])
# the step the deploy plan needs: the repoint script REFUSES to re-point when the policy already has the Production entry (it never edits an entry in place)
rbuf = io.StringIO()
with contextlib.redirect_stdout(rbuf), contextlib.redirect_stderr(rbuf):
    rcode = RP.main(["--policy", pol_host_f, "--from-destination", PRO_DEST, "--to-destination", PROD_DEST, "--to-pointer", B.REAL_HOUSE_POINTER, "--out", str(TMP / "seven.refused.json")])
check("the repoint script REFUSES to build the new entry from the host policy as it is today (the policy already has a Production entry): nothing is written", rcode == 3 and "already has an entry" in rbuf.getvalue() and not (TMP / "seven.refused.json").exists(), rbuf.getvalue()[:200])
# the new policy: built from the policy WITHOUT the Production entry (the Overview-only policy, the owner's kept `host-policy.json` backup) to the NEW pointer
pol_new_f = str(TMP / "seven.policy.new.json")
rbuf = io.StringIO()
with contextlib.redirect_stdout(rbuf), contextlib.redirect_stderr(rbuf):
    rcode = RP.main(["--policy", pol_pro_f, "--from-destination", PRO_DEST, "--to-destination", PROD_DEST, "--to-pointer", B.REAL_HOUSE_POINTER, "--out", pol_new_f])
check("the NEW policy (Overview entry, Production entry at the main page pointer) is made from the Overview-only policy with the repoint script", rcode == 0 and Path(pol_new_f).exists(), rbuf.getvalue()[:200])
host_pol, new_pol = json.loads(Path(pol_host_f).read_text(encoding="utf-8")), json.loads(Path(pol_new_f).read_text(encoding="utf-8"))
check("the two policies differ in ONE thing: the Production entry's pointers (the Overview entry, the gate, the hash of the protected card and the overlay values are identical)",
      host_pol["dashboards"][0] == new_pol["dashboards"][0] and host_pol["gate"] == new_pol["gate"]
      and host_pol["dashboards"][1]["protect"][0]["sha256"] == new_pol["dashboards"][1]["protect"][0]["sha256"] and new_pol["dashboards"][1]["protect"][0]["pointer"] == B.REAL_HOUSE_POINTER
      and host_pol["dashboards"][1]["protect"][0]["pointer"] == OLD_PTR_PROD
      and [o["value"] for o in host_pol["dashboards"][1]["overlay"]] == [o["value"] for o in new_pol["dashboards"][1]["overlay"]]
      and all(o["pointer"].startswith(B.REAL_HOUSE_POINTER + "/") for o in new_pol["dashboards"][1]["overlay"]))
# the applied candidate for the new layout, and what each command says about it
applied_new_f = str(TMP / "seven.new.applied")
code, out = run(["apply", "--policy", pol_new_f, "--destination", PROD_DEST, "--candidate", prod_generic_f, "--out", applied_new_f])
check("apply under the NEW policy writes the site layer into the real generic Production render (main page pointer)", code == 0 and Path(applied_new_f).exists(), out[:300])
applied_new_text = Path(applied_new_f).read_bytes().decode("utf-8")
check("the applied new file carries the site's block and not the generic one, ONCE, at the main page pointer", SITE_TYPE in applied_new_text and SITE_PACK in applied_new_text and SITE_VALUE in applied_new_text
      and f"type: {CARD}" not in applied_new_text and card_pointers(yaml.safe_load(applied_new_text), SITE_TYPE) == [B.REAL_HOUSE_POINTER])
code, out = run(["verify-live", "--policy", pol_new_f, "--destination", PROD_DEST, "--live", applied_new_f])
check("verify-live under the NEW policy PASSES on the applied new file", code == 0 and first_line(out) == f"{GATE}: PASS", out[:200])
code, out = run(["verify-live", "--policy", pol_new_f, "--destination", PROD_DEST, "--live", prod_generic_f])
check("verify-live under the NEW policy BLOCKS the generic render at the new pointer (exit 3): the control that shows the check can fail", code == 3 and first_line(out) == f"{GATE}: BLOCKED" and "differs from the site policy" in out, out[:300])
check("... and prints no site value", SITE_PACK not in out and SITE_VALUE not in out and SITE_TYPE not in out)
code, out = run(["verify-live", "--policy", pol_new_f, "--destination", PROD_DEST, "--live", old_live_f])
check("verify-live under the NEW policy BLOCKS the OLD layout on the host (it is the drift the plan has to recover from, expected until the file is replaced)", code == 3 and first_line(out) == f"{GATE}: BLOCKED", out[:300])
# the gate the deploy runs, in each order
code, out = run(["check", "--destination", PROD_DEST, "--live", old_live_f, "--candidate", applied_new_f, "--policy", pol_host_f])
check("ORDER 1 (file first, OLD policy still on the host): the deploy is BLOCKED (the candidate removes the protected layer at the old pointer): the policy must be moved FIRST", code == 3 and first_line(out) == f"{GATE}: BLOCKED" and "candidate" in out, out[:300])
code, out = run(["check", "--destination", PROD_DEST, "--live", old_live_f, "--candidate", applied_new_f, "--policy", pol_new_f])
check("ORDER 2 (NEW policy first, no flag): the deploy is BLOCKED, and the gate names the drift-recovery option (the live file differs from the policy at the protected pointer)", code == 3 and first_line(out) == f"{GATE}: BLOCKED" and "allow-drift-recovery" in out, out[:400])
code, out = run(["check", "--destination", PROD_DEST, "--live", old_live_f, "--candidate", applied_new_f, "--policy", pol_new_f, "--allow-drift-recovery"])
check("ORDER 2 (NEW policy first, WITH --allow-drift-recovery, which deploy-ha.ps1 spells -AllowDriftRecovery): the APPLIED new file PASSES with a WARNING", code == 0 and first_line(out) == f"{GATE}: PASS" and "WARNING" in out, out[:400])
check("... and prints no site value", SITE_PACK not in out and SITE_VALUE not in out and SITE_TYPE not in out)
code, out = run(["check", "--destination", PROD_DEST, "--live", old_live_f, "--candidate", prod_generic_f, "--policy", pol_new_f, "--allow-drift-recovery"])
check("ORDER 2 with the flag, the GENERIC render is still BLOCKED (the flag only forgives the live half: the candidate must carry the protected layer exactly)", code == 3 and first_line(out) == f"{GATE}: BLOCKED", out[:300])
code, out = run(["check", "--destination", PROD_DEST, "--live", applied_new_f, "--candidate", applied_new_f, "--policy", pol_new_f])
check("AFTER the replacement: the applied new file over itself passes under the NEW policy with no flag (the host and the policy agree again)", code == 0 and first_line(out) == f"{GATE}: PASS" and "WARNING" not in out, out[:300])
code, out = run(["check", "--destination", PROD_DEST, "--live", applied_new_f, "--candidate", prod_generic_f, "--policy", pol_new_f])
check("AFTER the replacement: a later generic deploy is BLOCKED under the NEW policy (the protection holds at the new pointer)", code == 3 and first_line(out) == f"{GATE}: BLOCKED", out[:300])
code, out = run(["verify-live", "--policy", pol_host_f, "--destination", PROD_DEST, "--live", old_live_f])
check("ROLLBACK: with the OLD policy put back and the OLD file restored, verify-live passes again (the old pair is a consistent state)", code == 0 and first_line(out) == f"{GATE}: PASS", out[:200])
code, out = run(["verify-live", "--policy", pol_host_f, "--destination", PROD_DEST, "--live", applied_new_f])
check("ROLLBACK ORDER: the OLD policy with the NEW file on the host is NOT a consistent state (BLOCKED): the policy and the file are always put back as a pair", code == 3 and first_line(out) == f"{GATE}: BLOCKED", out[:300])

shutil.rmtree(TMP, ignore_errors=True)
print()
if FAILURES:
    print(f"{len(FAILURES)} FAILED:")
    for f in FAILURES:
        print("  -", f)
    sys.exit(1)
print("All WP7 dashboard gate dry-run checks passed (the gate's own code over the real files; no host, no deploy).")
sys.exit(0)
