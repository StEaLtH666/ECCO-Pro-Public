# Firmware

ESPHome firmware and hardware-facing ECCO logic live here.

Planned contents include the known-good RS485/Modbus firmware, RTC correction logic, telemetry mappings, safe staged writes and future verified inverter-control functions.

Do not commit Wi-Fi credentials or API secrets. Use placeholders/templates for anything sensitive.

## G1 probe select (one-off, ONE-SHOT proof tool, never a setting)

The Free Power firmware carries one extra template select, "Free Power G1 Probe Current" (id `free_power_g1_amps_mode`; options Off, "185 A", "120 A"). It exists for a single owner-supervised proof that register 230 (Grid Charge Current) limits the battery charge current: two short Free Power leases through the existing transaction, one with 230 held at 185 A and one at 120 A.

- It is a one-off proof tool and never a setting. It is held in RAM only (no `restore_value`), so a reboot always returns it to Off, and it starts at Off. It writes nothing by itself.
- It is ONE-SHOT: the next Free Power START reads it and sets it back to Off, whatever the request is (also when the probe is ignored). A probe left armed (a crashed script, a click in the Home Assistant UI) can therefore only affect that one start, never a later one, for example a scheduled one.
- At Off the START computes the current from watts and volts exactly as before. Armed ("185 A" or "120 A") and only when the request is the maximum request (8000 W by default, the bound of the request number), the START uses that current instead, never above the value register 230 had before the lease; for any other request the probe is ignored. When the probe was armed the START logs one warning ("G1 probe APPLIED" or "G1 probe IGNORED") with the mode, the request, the pre-lease register 230 and the current used. The slot powers are still overlaid with the requested watts, and every restore is the unchanged Free Power restore.
- It is not exposed in any Home Assistant package or dashboard. Do not flash it, and do not leave it armed, without the owner's explicit go. The registry change scope is the chain entry `g1p1` (`registry/tests/_g1p1_scope.py`), pinned by `registry/tests/test_free_power_g1_probe.py`.
