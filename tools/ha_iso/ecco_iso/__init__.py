"""ecco_iso: the harness for the ISOLATED Home Assistant test instances (lane H1, 14 Dec 2026).

Everything here is SYNTHETIC and loopback-only. It never talks to a live Home Assistant, dongle, inverter or database.
The modules run INSIDE the ecco-l3 WSL distribution with the shared venv's Python (Home Assistant 2026.12.x);
tools/ha_iso/iso.py is the Windows-side driver that forwards a command into the distribution.
"""

__all__ = ["paths", "build", "proc", "client", "logs", "report"]
