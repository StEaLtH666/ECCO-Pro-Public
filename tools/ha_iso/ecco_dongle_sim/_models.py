"""The repository's own pure models, imported once for the simulator (K contract, F f4, G safe release, S small records, U urm, P profile v2, CAP capture).

The models come from <this folder>/models (copied by `iso.py build --sim` from the SOURCE under test, so the simulator answers the contract of the tree
being tested) or, when the simulator runs from a worktree (offline tests), from the repository's registry/ folder.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _find() -> Path:
    import os

    env = os.environ.get("ECCO_SIM_REGISTRY")           # offline tests only: run the model tests against another source's registry/ (an exported commit tree)
    for cand in ((Path(env),) if env else ()) + (HERE / "models", HERE.parent.parent.parent / "registry"):
        if (cand / "f4_model.py").exists():
            if str(cand) not in sys.path:
                sys.path.insert(0, str(cand))
            return cand
    raise ImportError("registry models (f4_model.py ...) not found next to the simulator or in the repository")


MODELS_DIR = _find()

import ecco_r1_contract as K  # noqa: E402
import f4_model as F  # noqa: E402
import fallback_profile_v2 as P  # noqa: E402
import gentle_charge_model as GM  # noqa: E402
import r1_small_model as S  # noqa: E402
import safe_release_model as G  # noqa: E402
import urm_model as U  # noqa: E402

try:  # the V1 capture model builds the profile and live-match texts; optional (a plain fallback text is used when it cannot be imported)
    import fallback_capture as CAP  # noqa: E402
except Exception:  # noqa: BLE001
    CAP = None

__all__ = ["K", "F", "G", "S", "U", "P", "GM", "CAP", "MODELS_DIR"]
