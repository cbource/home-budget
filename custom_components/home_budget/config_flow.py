"""Config flow: pick the one user who can see the budget."""

from __future__ import annotations

from typing import Any

import holidays
import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlowWithReload
from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er, selector

from . import privacy, region
from .const import (
    CONF_AI_CONSENT,
    CONF_AI_ENTITY,
    CONF_COUNTRY,
    CONF_GAINS_TAX,
    CONF_NOTIFY,
    CONF_OWNER,
    CONF_SAVINGS_TAX,
    CONF_SUBDIVISION,
    CONF_TAX_MODE,
    DOMAIN,
    LOCAL_AI_PLATFORMS,
)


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
    """Choose any AI task, or none. A non-local one has to be confirmed."""

    _pending: dict[str, Any]

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            self._pending = user_input
            entity_id = user_input.get(CONF_AI_ENTITY)
            if entity_id and privacy.is_external(self._platform(entity_id), LOCAL_AI_PLATFORMS):
                return await self.async_step_external()
            return await self.async_step_region()
        services = sorted(s for s in self.hass.services.async_services().get("notify", {}) if s.startswith("mobile_app_"))
        modes = selector.SelectSelector(
            selector.SelectSelectorConfig(options=list(region.TAX_MODES), translation_key="tax_mode")
        )
        schema = vol.Schema(
            {
                vol.Optional(CONF_COUNTRY): selector.CountrySelector(),
                vol.Required(CONF_TAX_MODE, default="auto"): modes,
                vol.Optional(CONF_AI_ENTITY): selector.EntitySelector(selector.EntitySelectorConfig(domain="ai_task")),
                vol.Optional(CONF_NOTIFY): selector.SelectSelector(
                    selector.SelectSelectorConfig(options=services, custom_value=True)
                ),
            }
        )
        suggested = {CONF_COUNTRY: self.hass.config.country, **self.config_entry.options}
        return self.async_show_form(step_id="init", data_schema=self.add_suggested_values_to_schema(schema, suggested))

    async def async_step_external(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        entity_id = self._pending[CONF_AI_ENTITY]
        errors = {}
        if user_input is not None:
            if user_input.get("confirm"):
                self._pending = {**self._pending, CONF_AI_CONSENT: entity_id}
                return await self.async_step_region()
            errors["base"] = "not_confirmed"
        state = self.hass.states.get(entity_id)
        return self.async_show_form(
            step_id="external",
            data_schema=vol.Schema({vol.Required("confirm", default=False): selector.BooleanSelector()}),
            errors=errors,
            description_placeholders={"name": state.name if state else entity_id, "provider": self._platform(entity_id)},
        )

    async def async_step_region(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Ask for a state or province where holidays differ by region."""
        if user_input is not None:
            self._pending = {**self._pending, **user_input}
            return await self.async_step_tax()
        country = self._country()
        found = await self.hass.async_add_executor_job(_subdivisions, country) if country else []
        if not found:
            return await self.async_step_tax()
        schema = vol.Schema(
            {vol.Optional(CONF_SUBDIVISION): selector.SelectSelector(selector.SelectSelectorConfig(options=found, mode="dropdown"))}
        )
        return self.async_show_form(
            step_id="region",
            data_schema=self.add_suggested_values_to_schema(schema, self.config_entry.options),
            description_placeholders={"country": country},
        )

    async def async_step_tax(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Ask for flat rates only when they would be used."""
        mode = self._pending.get(CONF_TAX_MODE, "auto")
        if user_input is not None or mode == "none" or (mode == "auto" and self._country() in region.PRESETS):
            return self.async_create_entry(data={**self._pending, **(user_input or {})})
        percent = selector.NumberSelector(
            selector.NumberSelectorConfig(min=0, max=70, step="any", unit_of_measurement="%", mode="box")
        )
        schema = vol.Schema(
            {vol.Optional(CONF_SAVINGS_TAX, default=0): percent, vol.Optional(CONF_GAINS_TAX, default=0): percent}
        )
        return self.async_show_form(
            step_id="tax", data_schema=self.add_suggested_values_to_schema(schema, self.config_entry.options)
        )

    def _country(self) -> str:
        return self._pending.get(CONF_COUNTRY) or self.hass.config.country or ""

    def _platform(self, entity_id: str) -> str:
        registered = er.async_get(self.hass).async_get(entity_id)
        return registered.platform if registered else "unknown"


def _subdivisions(country: str) -> list[str]:
    return list(holidays.list_supported_countries().get(country, []))
