"""Constants of the dongle simulator integration."""
DOMAIN = "ecco_dongle_sim"
SLUG = "ecco_clock_dongle"
SIGNAL = "ecco_dongle_sim_update"
PLATFORMS = ["sensor", "binary_sensor", "number", "select", "switch", "button"]
NOTIFY_SERVICE = "mobile_app_owner_phone"   # the placeholder target the alert scripts name (notify.mobile_app_OWNER_PHONE); service names are lower case
