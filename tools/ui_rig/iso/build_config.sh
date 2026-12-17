#!/bin/bash
# Build (or refresh) the isolated config of the lane. usage: build_config.sh [fresh]
# ISOLATION: loopback only, no default_config (no discovery, cloud, analytics, usb, bluetooth). No package is loaded: the entities come from ecco_sim.
# Refreshing keeps .storage and the database. DASH_RC and DASH_FIXUI name the folders whose ecco_production.yaml and ecco_geek.yaml are copied (read only copies).
. "$(dirname "${BASH_SOURCE[0]}")/env.sh"
if [ "$1" = "fresh" ]; then rm -rf "$CFG"; fi
mkdir -p $CFG/custom_components $CFG/www/ecco/sets $CFG/www/thirdparty $CFG/dashboards $CFG/themes
rm -rf $CFG/custom_components/ecco_sim
cp -r $WT/tools/ui_rig/ecco_sim/custom_components/ecco_sim $CFG/custom_components/ecco_sim
find $CFG/custom_components -name __pycache__ -prune -exec rm -rf {} \; 2>/dev/null
cp $TP/button-card/button-card.js $CFG/www/thirdparty/button-card.js
cp $TP/apexcharts-card/apexcharts-card.js $CFG/www/thirdparty/apexcharts-card.js
cp $TP/lovelace-card-mod/card-mod.js $CFG/www/thirdparty/card-mod.js
cp $TP/lovelace-layout-card/layout-card.js $CFG/www/thirdparty/layout-card.js
cp $TP/lovelace-mushroom/mushroom.js $CFG/www/thirdparty/mushroom.js
cp $TP/mini-graph-card/mini-graph-card-bundle.js $CFG/www/thirdparty/mini-graph-card.js
cp $TP/power-flow-card-plus/power-flow-card-plus.js $CFG/www/thirdparty/power-flow-card-plus.js
cp $TP/stack-in-card/stack-in-card.js $CFG/www/thirdparty/stack-in-card.js
cp $TP/sunsynk-power-flow-card/sunsynk-power-flow-card.js $CFG/www/thirdparty/sunsynk-power-flow-card.js
DASH_RC=${DASH_RC:-/mnt/c/ECCO/workstreams/v1-rc-int/home-assistant/dashboards}
DASH_FIXUI=${DASH_FIXUI:-/mnt/c/ECCO/workstreams/v1-fix-ui/home-assistant/dashboards}
[ -f $DASH_RC/ecco_production.yaml ] && cp $DASH_RC/ecco_production.yaml $CFG/dashboards/ecco_production.yaml
[ -f $DASH_RC/ecco_geek.yaml ] && cp $DASH_RC/ecco_geek.yaml $CFG/dashboards/ecco_geek.yaml
[ -f $DASH_FIXUI/ecco_production.yaml ] && cp $DASH_FIXUI/ecco_production.yaml $CFG/dashboards/fixui_production.yaml
[ -f $DASH_FIXUI/ecco_geek.yaml ] && cp $DASH_FIXUI/ecco_geek.yaml $CFG/dashboards/fixui_geek.yaml
# generic fill: every entity id the dashboards name that the scenario table does not supply gets a harmless default state (otherwise the real frontend draws "Entity not available")
$PY $HERE/fill_ids.py $CFG/custom_components/ecco_sim/data/scenarios.json $CFG/custom_components/ecco_sim/data/filled.json $CFG/dashboards/*.yaml
# the test dashboards of the F1 gate are STORED dashboards created through the instance websocket API (lib/iso_f1_dashboards.mjs), not files
for f in ecco_production ecco_geek fixui_production fixui_geek; do [ -f $CFG/dashboards/$f.yaml ] || echo "views: []" > $CFG/dashboards/$f.yaml; done
cat > $CFG/configuration.yaml <<EOC
# ISOLATED TEST INSTANCE of the render rig (synthetic data, not a live system). Loopback only. No default_config, no packages.
homeassistant:
  name: ECCO isolated test
  unit_system: metric
  time_zone: Europe/London
  currency: GBP
  country: GB
  latitude: 52.0
  longitude: -1.5
  elevation: 100
http:
  server_host: 127.0.0.1
  server_port: $PORT
api:
websocket_api:
frontend:
config:
history:
logbook:
recorder:
  db_url: sqlite:///$CFG/home-assistant_v2.db
  commit_interval: 1
  auto_purge: false
sun:
system_log:
persistent_notification:
lovelace:
  dashboards:
    ecco-production:
      mode: yaml
      title: ECCO Production
      icon: mdi:home-lightning-bolt
      show_in_sidebar: true
      filename: dashboards/ecco_production.yaml
    ecco-geek:
      mode: yaml
      title: ECCO Geek
      icon: mdi:code-tags
      show_in_sidebar: true
      require_admin: true
      filename: dashboards/ecco_geek.yaml
    fixui-production:
      mode: yaml
      title: Production (fix-ui)
      icon: mdi:home-lightning-bolt
      show_in_sidebar: true
      filename: dashboards/fixui_production.yaml
    fixui-geek:
      mode: yaml
      title: Geek (fix-ui)
      icon: mdi:code-tags
      show_in_sidebar: true
      require_admin: true
      filename: dashboards/fixui_geek.yaml
template:
  - weather:
      - name: Forecast home
        unique_id: ecco_iso_weather
        condition_template: "partlycloudy"
        temperature_template: "{{ 7.4 }}"
        temperature_unit: "\u00B0C"
        humidity_template: "{{ 78 }}"
        pressure_template: "{{ 1011 }}"
        pressure_unit: "hPa"
        wind_speed_template: "{{ 14 }}"
        wind_speed_unit: "km/h"
        forecast_daily_template: >-
          {% set conds = ['cloudy','partlycloudy','rainy','sunny','cloudy'] %}
          {% set out = namespace(l=[]) %}
          {% for n in range(1, 6) %}
          {% set out.l = out.l + [{'datetime': (now().replace(hour=12, minute=0, second=0, microsecond=0) + timedelta(days=n)).isoformat(), 'condition': conds[n-1], 'temperature': 6 + n, 'templow': 1 + n, 'precipitation_probability': 10 * n}] %}
          {% endfor %}
          {{ out.l }}
        forecast_hourly_template: >-
          {% set out = namespace(l=[]) %}
          {% for n in range(1, 25) %}
          {% set out.l = out.l + [{'datetime': (now().replace(minute=0, second=0, microsecond=0) + timedelta(hours=n)).isoformat(), 'condition': 'cloudy', 'temperature': 5 + (n % 5), 'precipitation_probability': 5 * (n % 6)}] %}
          {% endfor %}
          {{ out.l }}
ecco_sim:
  skip_entities:
    - sun.sun
    - weather.forecast_home
EOC
echo "config built in $CFG (port $PORT)"
