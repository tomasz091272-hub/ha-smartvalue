"""Formularz dodawania integracji."""

from __future__ import annotations

from collections.abc import Mapping
import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import SmartValueAuthError, SmartValueClient, SmartValueError
from .const import (
    CONF_DEVADDR,
    CONF_DEVCODE,
    CONF_PN,
    CONF_SN,
    DEFAULT_DEVADDR,
    DEFAULT_DEVCODE,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)

PASSWORD = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))

USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_USERNAME): str,
        vol.Required(CONF_PASSWORD): PASSWORD,
        vol.Required(CONF_PN): str,
        vol.Required(CONF_SN): str,
        vol.Required(CONF_DEVCODE, default=DEFAULT_DEVCODE): str,
        vol.Required(CONF_DEVADDR, default=DEFAULT_DEVADDR): str,
    }
)


class SmartValueConfigFlow(ConfigFlow, domain=DOMAIN):
    """Dodawanie falownika."""

    VERSION = 1

    async def _check(self, data: Mapping[str, Any]) -> tuple[dict[str, str], str]:
        client = SmartValueClient(
            async_get_clientsession(self.hass),
            data[CONF_USERNAME],
            data[CONF_PASSWORD],
            data[CONF_PN],
            data[CONF_SN],
            data[CONF_DEVCODE],
            data[CONF_DEVADDR],
        )
        try:
            await client.async_login()
        except SmartValueAuthError as err:
            _LOGGER.warning("Logowanie odrzucone przez chmurę: %s", err)
            return {"base": "invalid_auth"}, str(err)
        except SmartValueError as err:
            _LOGGER.warning("Brak połączenia z chmurą: %s", err)
            return {"base": "cannot_connect"}, str(err)
        try:
            await client.async_get_fields()
        except SmartValueError as err:
            _LOGGER.warning("Logowanie poprawne, ale brak danych falownika: %s", err)
            return {"base": "no_data"}, str(err)
        return {}, ""

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Pierwszy i jedyny krok."""
        errors: dict[str, str] = {}
        reason = ""
        if user_input is not None:
            await self.async_set_unique_id(user_input[CONF_PN].strip())
            self._abort_if_unique_id_configured()
            errors, reason = await self._check(user_input)
            if not errors:
                return self.async_create_entry(
                    title="Falownik przyczepa", data=user_input
                )
        suggested = {k: v for k, v in (user_input or {}).items() if k != CONF_PASSWORD}
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(USER_SCHEMA, suggested),
            errors=errors,
            description_placeholders={"reason": reason or "-"},
        )

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        """Chmura przestała przyjmować hasło."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Zapytaj o nowe hasło."""
        errors: dict[str, str] = {}
        reason = ""
        entry = self._get_reauth_entry()
        if user_input is not None:
            errors, reason = await self._check({**entry.data, **user_input})
            if not errors:
                return self.async_update_reload_and_abort(
                    entry, data_updates=user_input
                )
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({vol.Required(CONF_PASSWORD): PASSWORD}),
            errors=errors,
            description_placeholders={"reason": reason or "-"},
        )
