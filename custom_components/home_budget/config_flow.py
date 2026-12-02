"""Config flow: pick the one user who can see the budget."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlowWithReload
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import AI_PLATFORM, CONF_AI_ENTITY, CONF_NOTIFY, CONF_OWNER, DOMAIN


class HomeBudgetConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlowWithReload:
        return HomeBudgetOptionsFlow()

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        return await self._async_pick("user", user_input)

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        return await self._async_pick("reconfigure", user_input)

    async def _async_pick(self, step: str, user_input: dict[str, Any] | None) -> ConfigFlowResult:
        users = [
            u for u in await self.hass.auth.async_get_users() if u.is_active and not u.system_generated
        ]
        if user_input is not None and user_input[CONF_OWNER] in {u.id for u in users}:
            if step == "reconfigure":
                return self.async_update_reload_and_abort(self._get_reconfigure_entry(), data=user_input)
            return self.async_create_entry(title="Home Budget", data=user_input)
        options = [selector.SelectOptionDict(value=u.id, label=u.name or u.id) for u in users]
        schema = vol.Schema(
            {vol.Required(CONF_OWNER): selector.SelectSelector(selector.SelectSelectorConfig(options=options))}
        )
        return self.async_show_form(step_id=step, data_schema=schema)


class HomeBudgetOptionsFlow(OptionsFlowWithReload):
    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        services = sorted(s for s in self.hass.services.async_services().get("notify", {}) if s.startswith("mobile_app_"))
        schema = vol.Schema(
            {
                vol.Optional(CONF_AI_ENTITY): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="ai_task", integration=AI_PLATFORM)
                ),
                vol.Optional(CONF_NOTIFY): selector.SelectSelector(
                    selector.SelectSelectorConfig(options=services, custom_value=True)
                ),
            }
        )
        return self.async_show_form(
            step_id="init", data_schema=self.add_suggested_values_to_schema(schema, self.config_entry.options)
        )
