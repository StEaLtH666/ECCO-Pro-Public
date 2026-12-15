"""scenarios.cli: run ONE behaviour suite against an instance that is already built and running (inside the distribution).

  python -m scenarios.cli run SUITE --name N --out DIR [--label L] [--only a,b,c]
  python -m scenarios.cli list

Exit code 0: every check held; 1: a check failed; 2: usage or an exception before the suite could run. The short report is printed and written to DIR.
"""
from __future__ import annotations

import argparse
import importlib
import sys
import traceback

from . import lab as L

SUITES = ["alerts", "scripts", "clocks", "restart", "recorder", "egress", "patchproof"]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="scenarios")
    ap.add_argument("cmd")
    ap.add_argument("suite", nargs="?")
    ap.add_argument("--name", default="a1")
    ap.add_argument("--lane", default=None)
    ap.add_argument("--out", default="/tmp")
    ap.add_argument("--label", default="run")
    ap.add_argument("--only", default="")
    ap.add_argument("--cases", default="", help="alerts: run only these catalogue cases (the mutation runner uses it)")
    a = ap.parse_args(argv)
    if a.cmd == "list":
        print("\n".join(SUITES))
        return 0
    if a.cmd != "run" or a.suite not in SUITES:
        print("usage: run <" + "|".join(SUITES) + "> --name N --out DIR [--label L] [--only a,b]")
        return 2
    mod = importlib.import_module(f"scenarios.suite_{a.suite}")
    lab = L.Lab(a.name, a.lane)
    rec = L.Rec(a.suite, a.label, a.out)
    only = [x for x in a.only.split(",") if x] or None
    if a.cases:
        import os

        os.environ["ECCO_CASES"] = a.cases
    try:
        mod.run(lab, rec, only) if only is not None else mod.run(lab, rec)
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        rec.check("suite.exception", "the suite ran to its end", False, traceback.format_exc()[-300:], "no exception")
    finally:
        if lab.tap:
            lab.tap.stop()
        rec.write()
    print(rec.summary())
    return 0 if not rec.failed else 1


if __name__ == "__main__":
    sys.exit(main())
