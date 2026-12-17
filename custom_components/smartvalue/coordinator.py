"""Cykliczne pobieranie danych."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import SmartValueAuthError, SmartValueClient, SmartValueError
from .const import DOMAIN, UPDATE_INTERVAL

_LOGGER = logging.getLogger(__name__)


class SmartValueCoordinator(DataUpdateCoordinator[dict[str, dict[str, Any]]]):
    """Pobiera odczyty jednego falownika."""

    def __init__(
        self, hass: HomeAssistant, entry: ConfigEntry, client: SmartValueClient
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=UPDATE_INTERVAL,
        )
        self._client = client

    async def _async_update_data(self) -> dict[str, dict[str, Any]]:
        try:
            return await self._client.async_get_fields()
        except SmartValueAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except SmartValueError as err:
            raise UpdateFailed(str(err)) from err
