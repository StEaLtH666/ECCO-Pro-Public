#!/usr/bin/env python3
"""Re-point one dashboard's site-layer policy entry to another dashboard file, locally (HA8, review VH3-02).

The Production dashboard carries the same Real House card block as the installed Overview, so the site layer that protects the card in the Overview (the private card type, the scene pack,
the plate variant: see docs/user/site-render.md) must protect it in the Production file too, at the card's pointer in THAT file. No existing command makes that entry: `make-policy` needs a
live copy of the file, and the Production file is not on the host yet. This script builds it from the Overview's entry:

    python tools/ecco_dashboard_repoint.py --policy P --from-destination D1 --to-destination D2 --to-pointer /json/pointer --out O

P is a LOCAL copy of the host's /config/ecco/site-local/dashboard-protection.json (read-only; this script never touches the host). D1 is the destination of the entry to copy (the Overview),
D2 the destination of the new entry (the Production file) and --to-pointer the pointer of the same card in D2's file. The entry of D1 must protect exactly ONE pointer (its card) and every overlay
pointer of the entry must lie under it; the script rewrites that pointer prefix to --to-pointer in the protect entry and in every overlay operation, keeps the protect sha256 and the overlay values
unchanged, copies the entry's required resources, and writes the WHOLE policy (every original entry, unchanged, and the new one) to O. O never exists beforehand (the script refuses to overwrite).
The result is validated by the guard's own policy rules before it is written.

What the script does NOT do (each is a separate, visible step, see home-assistant/dashboards/README.md): it does not prove that the new entry fits the render (`ecco_dashboard_guard.py apply`
refuses unless the applied render matches the protected hash), it does not read a dashboard, it makes no network or host access, it does not deploy, and it never edits P. The protect hash is the
canonical hash of the Overview's live card: it equals the Production card's hash only when the two cards are the same block with the same overlay, which `apply` proves.

OUTPUT. One line: "REPOINT: OK ..." or "REPOINT: REFUSED <reason>"; counts and pointers only, never a value of the policy. EXIT. 0 = written. 2 = refused input (a usage error, an unreadable or
invalid policy, an existing --out). 3 = refused by a rule (no entry for D1, an entry for D2 already, not exactly one protect pointer, an overlay outside it, a bad --to-pointer).
Standard library; reuses the guard's parser and validator (tools/ecco_dashboard_guard.py, unchanged). Writes only --out.
"""

from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ecco_dashboard_guard as G  # noqa: E402

EXIT_OK, EXIT_ERROR, EXIT_RULE = 0, 2, 3


class Rule(Exception):
    """A rule refused the operation (exit 3)."""


def read_policy_object(path: str) -> dict:
    """The policy file as a JSON object (duplicate keys refused, as the guard does), after the guard's own validation of it."""
    G.load_policy(path)   # raises GuardError for anything the guard would refuse
    raw = Path(path).read_bytes().decode("utf-8-sig")
    return json.loads(raw, object_pairs_hook=G._no_dupes, parse_constant=G._no_constants)


def rewrite_prefix(pointer: str, old: list[str], new: list[str], what: str) -> str:
    toks = G.parse_pointer(pointer, what)
    if not G.under(toks, old):
        raise Rule(f"{what} is not inside the protected pointer")
    return G.fmt_pointer(new + toks[len(old):])


def repoint(policy: dict, from_dest: str, to_dest: str, to_pointer: str) -> tuple[dict, int, int]:
    """The policy with one more entry: a copy of the entry of `from_dest` at `to_pointer` for `to_dest`. Returns (policy, protect count, overlay count)."""
    new_tokens = G.parse_pointer(to_pointer, "--to-pointer")
    if not new_tokens:
        raise Rule("--to-pointer must name a card, not the whole document")
    entries = [e for e in policy["dashboards"] if e.get("destination") == from_dest]
    if len(entries) != 1:
        raise Rule("the policy has no entry for --from-destination (the destination must be spelled exactly as the policy has it)")
    if any(str(e.get("destination", "")).lower() == to_dest.lower() for e in policy["dashboards"]):
        raise Rule("the policy already has an entry for --to-destination (or one that differs only in letter case)")
    src = entries[0]
    protect = src.get("protect", [])
    if len(protect) != 1:
        raise Rule(f"the entry must protect exactly one pointer (its card); it protects {len(protect)}")
    old_ptr = protect[0]["pointer"]
    old_tokens = G.parse_pointer(old_ptr, "protect pointer")
    if not old_tokens:
        raise Rule("the protected pointer is the whole document: there is no card to re-point")
    entry = {
        "destination": to_dest,
        "protect": [{"pointer": G.fmt_pointer(new_tokens), "sha256": protect[0]["sha256"]}],
        "overlay": [{"pointer": rewrite_prefix(op["pointer"], old_tokens, new_tokens, "an overlay pointer"), "value": copy.deepcopy(op["value"])} for op in src.get("overlay", [])],
    }
    if src.get("require_resources"):
        entry["require_resources"] = copy.deepcopy(src["require_resources"])
    out = copy.deepcopy(policy)
    out["dashboards"].append(entry)
    G.validate_policy(json.loads(json.dumps(out)))   # the guard's own rules on the result: nothing invalid is ever written
    return out, 1, len(entry["overlay"])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="ecco_dashboard_repoint.py", add_help=True, description="Re-point a dashboard's site-layer policy entry to another dashboard file (local, no host access).")
    ap.add_argument("--policy", required=True, help="a LOCAL copy of the host's dashboard protection policy")
    ap.add_argument("--from-destination", required=True, help="the destination of the entry to copy, exactly as the policy spells it")
    ap.add_argument("--to-destination", required=True, help="the destination of the new entry")
    ap.add_argument("--to-pointer", required=True, help="the JSON pointer of the same card in the new destination's file")
    ap.add_argument("--out", required=True, help="the new policy file (must not exist)")

    def usage(message: str) -> None:   # option names only, never an argument value (as the guard does)
        print("REPOINT: REFUSED usage error: " + ("a required option is missing" if "required" in message else "an option is unknown, repeated or has no value") + " (see --help)")
        raise SystemExit(EXIT_ERROR)

    ap.error = usage  # type: ignore[assignment]
    try:
        args = ap.parse_args(argv)
    except SystemExit as ex:
        return int(ex.code or EXIT_ERROR) if ex.code else EXIT_OK
    try:
        from_dest = G.validate_destination(args.from_destination, "--from-destination")
        to_dest = G.validate_destination(args.to_destination, "--to-destination")
        policy = read_policy_object(args.policy)
        out, n_protect, n_overlay = repoint(policy, from_dest, to_dest, args.to_pointer)
        G.write_new(args.out, (json.dumps(out, indent=2, ensure_ascii=False) + "\n").encode("utf-8"), "--out")
    except Rule as ex:
        print(f"REPOINT: REFUSED {ex}")
        return EXIT_RULE
    except G.GuardError as ex:
        print(f"REPOINT: REFUSED {ex}")
        return EXIT_ERROR
    print(f"REPOINT: OK re-pointed {n_protect} protect and {n_overlay} overlay operation(s) from {G.safe(from_dest)} to {G.safe(to_dest)} at {G.safe(args.to_pointer)}; the policy now has "
          f"{len(out['dashboards'])} entries; wrote --out (it holds site values: keep it local, never commit or publish it)")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
