from __future__ import annotations

from homeassistant import config_entries
from .const import DOMAIN


class ShuiFeiConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """YAML import 自动建 entry."""

    VERSION = 1

    async def async_step_import(self, user_input=None):
        await self.async_set_unique_id("shuifei_default")
        self._abort_if_unique_id_configured()
        return self.async_create_entry(title="家庭水费账单", data={})
