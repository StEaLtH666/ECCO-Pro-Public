"""Constants of the external-input stubs. Entity ids are the repository's PLACEHOLDER ids (never a site's meter numbers)."""
DOMAIN = "ecco_ext_stubs"
SIGNAL = "ecco_ext_stubs_update"
OCT = "octopus_energy_electricity_your_meter_serial"
IMP = f"{OCT}_your_import_mpan"
EXP = f"{OCT}_your_export_mpan_export"

# key -> (platform, entity id, name, unit, device_class, state_class)
SENSORS = {
    "imp_cur": ("sensor", f"sensor.{IMP}_current_rate", "Octopus import current rate", "GBP/kWh", None, None),
    "imp_next": ("sensor", f"sensor.{IMP}_next_rate", "Octopus import next rate", "GBP/kWh", None, None),
    "exp_cur": ("sensor", f"sensor.{EXP}_current_rate", "Octopus export current rate", "GBP/kWh", None, None),
    "exp_next": ("sensor", f"sensor.{EXP}_next_rate", "Octopus export next rate", "GBP/kWh", None, None),
    "fs_today": ("sensor", "sensor.energy_production_today", "Forecast.Solar energy production today", "kWh", "energy", None),
    "fs_remaining": ("sensor", "sensor.energy_production_today_remaining", "Forecast.Solar energy production today remaining", "kWh", "energy", None),
    "fs_tomorrow": ("sensor", "sensor.energy_production_tomorrow", "Forecast.Solar energy production tomorrow", "kWh", "energy", None),
    "fs_now": ("sensor", "sensor.power_production_now", "Forecast.Solar power production now", "W", "power", None),
    "fs_hour": ("sensor", "sensor.energy_current_hour", "Forecast.Solar energy current hour", "kWh", "energy", None),
    "fs_next_hour": ("sensor", "sensor.energy_next_hour", "Forecast.Solar energy next hour", "kWh", "energy", None),
    "sc_today": ("sensor", "sensor.solcast_pv_forecast_forecast_today", "Solcast forecast today", "kWh", "energy", None),
    "sc_remaining": ("sensor", "sensor.solcast_pv_forecast_forecast_remaining_today", "Solcast forecast remaining today", "kWh", "energy", None),
    "sc_tomorrow": ("sensor", "sensor.solcast_pv_forecast_forecast_tomorrow", "Solcast forecast tomorrow", "kWh", "energy", None),
    "sc_polled": ("sensor", "sensor.solcast_pv_forecast_api_last_polled", "Solcast API last polled", None, "timestamp", None),
}
EVENTS = {
    "imp_rates": f"event.{IMP}_next_day_rates",
    "exp_rates": f"event.{EXP}_next_day_rates",
    "imp_day": f"event.{IMP}_current_day_rates",       # ui5 lane E: the ECCO tariff layer reads today's list for the cheapest / dearest rate and the next rate
}
WEATHER_ID = "weather.forecast_home"
