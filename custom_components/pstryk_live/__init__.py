"""Pstryk Live Consumption integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import PstrykApi
from .const import CONF_API_TOKEN
from .coordinator import PstrykCoordinator

PLATFORMS: list[Platform] = [Platform.SENSOR]

PstrykConfigEntry = ConfigEntry[PstrykCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: PstrykConfigEntry) -> bool:
    api = PstrykApi(async_get_clientsession(hass), entry.data[CONF_API_TOKEN])
    coordinator = PstrykCoordinator(hass, entry, api)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: PstrykConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def _async_reload(hass: HomeAssistant, entry: PstrykConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)
