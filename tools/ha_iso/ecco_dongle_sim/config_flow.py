"""Config flow: the simulator is created by an import step from the YAML key `ecco_dongle_sim:` (no user interaction)."""
from __future__ import annotations

from homeassistant import config_entries

from .const import DOMAIN


class SimFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_import(self, user_input=None):
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        return self.async_create_entry(title="ECCO Clock Dongle (simulated)", data={})

    async def async_step_user(self, user_input=None):
        return self.async_abort(reason="single_instance_allowed")
