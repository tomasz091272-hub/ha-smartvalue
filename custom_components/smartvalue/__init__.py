"""Integracja SmartValue (tylko odczyt)."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import SmartValueClient
from .const import CONF_DEVADDR, CONF_DEVCODE, CONF_PN, CONF_SN
from .coordinator import SmartValueCoordinator

PLATFORMS = [Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Uruchom integrację."""
    data = entry.data
    client = SmartValueClient(
        async_get_clientsession(hass),
        data[CONF_USERNAME],
        data[CONF_PASSWORD],
        data[CONF_PN],
        data[CONF_SN],
        data[CONF_DEVCODE],
        data[CONF_DEVADDR],
    )
    coordinator = SmartValueCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Wyłącz integrację."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
