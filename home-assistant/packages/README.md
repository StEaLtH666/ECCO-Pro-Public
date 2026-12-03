# Home Assistant packages

ECCO's Home Assistant packages: helpers, template sensors, scripts, schedules, System Health, the supervision heartbeat and the
fallback status / operator wrappers. They are plain YAML that you deploy yourself (see `deployment/ha-manifest.yaml` for the
deployable set).

Entity ids use the default device slug `ecco_clock_dongle` and the tariff entities use `your_*` placeholders. If your
installation differs, render a site copy with `tools/ecco_site_render.py` (see `ecco_site.example.yaml`) and deploy that copy.

`ecco_gentle_charge.yaml` is the Home Assistant side of the dongle's Gentle charge executor (register 230 only): the plan hand-over, the guarded start, the alerts and their helpers. NOT installed and not live-proven; install it only after the Gentle firmware flash is proven (its dongle entities are absent, and read unknown, until then). It writes no inverter register: it sends the plan and presses the dongle's own START button, and it never presses END.
