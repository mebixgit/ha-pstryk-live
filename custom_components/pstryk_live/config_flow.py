"""Config flow for Pstryk Live Consumption."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import timedelta
import hashlib
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util

from .api import PstrykApi, PstrykAuthError, PstrykError
from .const import (
    CONF_API_TOKEN,
    CONF_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    MIN_SCAN_INTERVAL,
)

TOKEN_SCHEMA = vol.Schema({vol.Required(CONF_API_TOKEN): str})


async def _validate(hass, token: str) -> str | None:
    """Return an error key, or None when the token works."""
    api = PstrykApi(async_get_clientsession(hass), token)
    now = dt_util.utcnow()
    try:
        await api.unified_metrics(
            metrics="meter_values",
            resolution="minute",
            window_start=now - timedelta(minutes=10),
            window_end=now,
        )
    except PstrykAuthError:
        return "invalid_auth"
    except PstrykError:
        return "cannot_connect"
    return None


def _unique_id(token: str) -> str:
    # Don't store the token itself as the unique id.
    return hashlib.sha256(token.strip().encode()).hexdigest()[:16]


class PstrykConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            token = user_input[CONF_API_TOKEN].strip()
            await self.async_set_unique_id(_unique_id(token))
            self._abort_if_unique_id_configured()
            if (err := await _validate(self.hass, token)) is None:
                return self.async_create_entry(
                    title="Pstryk", data={CONF_API_TOKEN: token}
                )
            errors["base"] = err
        return self.async_show_form(
            step_id="user", data_schema=TOKEN_SCHEMA, errors=errors
        )

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            token = user_input[CONF_API_TOKEN].strip()
            if (err := await _validate(self.hass, token)) is None:
                return self.async_update_reload_and_abort(
                    self._get_reauth_entry(), data={CONF_API_TOKEN: token}
                )
            errors["base"] = err
        return self.async_show_form(
            step_id="reauth_confirm", data_schema=TOKEN_SCHEMA, errors=errors
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return PstrykOptionsFlow()


class PstrykOptionsFlow(OptionsFlow):
    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        current = self.config_entry.options.get(
            CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL
        )
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_SCAN_INTERVAL, default=current): vol.All(
                        vol.Coerce(int), vol.Range(min=MIN_SCAN_INTERVAL, max=3600)
                    )
                }
            ),
        )
