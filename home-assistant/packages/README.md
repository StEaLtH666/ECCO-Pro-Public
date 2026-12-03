# Home Assistant packages

ECCO's Home Assistant packages: helpers, template sensors, scripts, schedules, System Health, the supervision heartbeat and the
fallback status / operator wrappers. They are plain YAML that you deploy yourself (see `deployment/ha-manifest.yaml` for the
deployable set).

Entity ids use the default device slug `ecco_clock_dongle` and the tariff entities use `your_*` placeholders. If your
installation differs, render a site copy with `tools/ecco_site_render.py` (see `ecco_site.example.yaml`) and deploy that copy.

`ecco_gentle_charge.yaml` is the Home Assistant side of the dongle's Gentle charge executor (register 230 only): the plan hand-over, the guarded start, the alerts and their helpers. NOT installed and not live-proven; install it only after the Gentle firmware flash is proven (its dongle entities are absent, and read unknown, until then). It writes no inverter register: it sends the plan and presses the dongle's own START button, and it never presses END. The dongle firmware bounds its Gentle write enable (the arm a START needs) to `ecco_gentle_arm_window_ms` (60 s, one START: a START after the window is refused as not armed); the package's write-enable cleanup automation is a second layer behind that bound (and gives the notification). Two offline suites pin the pair: `home-assistant/tests/test_ecco_gentle_firmware_contract.py` (names, shapes and the arm-window arithmetic of the real firmware YAML against the real package) and `home-assistant/tests/test_ecco_gentle_plan_acceptance.py` (what the package sends against the core's plan check, in the simulator, including the repeated hour of the autumn clock change: the plan inputs accept the dongle's naive configuration stamp one hour older than the real clock only in the second pass of that hour, so a lease running through the change keeps its plan hand-over).
