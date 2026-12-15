"""ECCO test stub (lane H2): stands in for the ESPHome integration of ONE isolated test instance so that the legacy inventory package's SmartDeye silence rule can be observed.
It serves three entities of the platform `esphome` whose ids carry the SmartDeye marker and that are permanently UNAVAILABLE, like the entities of an unplugged ESPHome device whose
config entry is still loaded. Home Assistant writes their `unavailable` state when the entities are added, so their last_changed is the START of the process. No network, no device."""
DOMAIN = "esphome"
