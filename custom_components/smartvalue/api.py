"""Klient chmury ValueClouds (SmartValue). Tylko odczyt."""

from __future__ import annotations

import hashlib
import hmac
from typing import Any

import aiohttp

BASE_URL = "https://api.valueclouds.com"
PROJECT = "IOT"
LANGUAGE = "en_US"
APP_VERSION = "2.35.9.1"
TIMEOUT = aiohttp.ClientTimeout(total=45)

# Kolejność jest celowa: najpierw logowanie jak w aplikacji, potem jak na stronie.
LOGIN_PATHS = ("/ppr/app/login/pub/login", "/ppr/web/login/login")
DATA_PATH = "/ppe/api/auth/web/querySPDeviceLastData"
FULL_DATA_PATH = "/ppe/api/auth/web/queryDeviceOneDataxxx"


class SmartValueError(Exception):
    """Chmura nie odpowiedziała poprawnie."""


class SmartValueRejected(SmartValueError):
    """Chmura odpowiedziała, ale odmówiła."""


class SmartValueAuthError(SmartValueRejected):
    """Chmura odrzuciła logowanie."""


def parse_fields(data: Any) -> dict[str, dict[str, Any]]:
    """Zamień odpowiedź chmury na słownik pól według identyfikatora."""
    items: list[Any] = []
    if isinstance(data, list):
        items = data
    elif isinstance(data, dict):
        pars = data.get("pars")
        if isinstance(pars, dict):
            for group in pars.values():
                if isinstance(group, list):
                    items.extend(group)
    fields: dict[str, dict[str, Any]] = {}
    for item in items:
        if not isinstance(item, dict) or not item.get("id"):
            continue
        key = str(item["id"])
        title = item.get("title") or item.get("par") or key
        fields[key] = {
            "title": str(title).strip(),
            "unit": str(item.get("unit") or "").strip(),
            "value": item.get("val"),
        }
    return fields


class SmartValueClient:
    """Loguje się i pobiera ostatnie dane jednego urządzenia."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        username: str,
        password: str,
        pn: str,
        sn: str,
        devcode: str,
        devaddr: str,
        base_url: str = BASE_URL,
    ) -> None:
        self._session = session
        self._username = username.strip()
        self._password_hash = hashlib.sha1(password.encode("utf-8")).hexdigest()
        self._params = {
            "pn": pn.strip(),
            "sn": sn.strip(),
            "devcode": devcode.strip(),
            "devaddr": devaddr.strip(),
            "i18n": LANGUAGE,
        }
        self._base_url = base_url
        self._token = ""
        self._secret = ""
        self._auth = ""

    def _headers(self, path: str) -> dict[str, str]:
        sign = ""
        if self._secret:
            sign = hmac.new(
                self._secret.encode(), path.encode(), hashlib.sha256
            ).hexdigest()
        return {
            "Accept": "application/json",
            "User-Agent": f"SmartValue/{APP_VERSION}(Android:13)",
            "i18n": LANGUAGE,
            "lang": LANGUAGE,
            "version": f"android;{APP_VERSION}",
            "project": PROJECT,
            "token": self._token,
            "Auth": self._auth,
            "sign": sign,
        }

    async def _request(
        self, method: str, path: str, **kwargs: Any
    ) -> tuple[dict[str, Any], Any]:
        try:
            async with self._session.request(
                method,
                self._base_url + path,
                headers=self._headers(path),
                timeout=TIMEOUT,
                **kwargs,
            ) as resp:
                if resp.status in (401, 403):
                    raise SmartValueRejected(f"HTTP {resp.status}")
                if resp.status != 200:
                    raise SmartValueError(f"HTTP {resp.status}")
                body = await resp.json(content_type=None)
                headers = resp.headers
        except (aiohttp.ClientError, TimeoutError) as err:
            raise SmartValueError(type(err).__name__) from err
        except ValueError as err:
            raise SmartValueError("nieczytelna odpowiedź") from err
        if not isinstance(body, dict):
            raise SmartValueError("nieczytelna odpowiedź")
        ok = body.get("success") is True or (
            body.get("success") is None and body.get("code") in (0, 200, "0", "200")
        )
        if not ok:
            text = body.get("errorMessage") or body.get("message") or "brak opisu"
            raise SmartValueRejected(f"kod {body.get('code')}: {text}")
        return body, headers

    async def async_login(self) -> None:
        """Zaloguj się. Przy odmowie podaj powód z chmury."""
        reasons: list[str] = []
        last: SmartValueError | None = None
        for path in LOGIN_PATHS:
            self._token = self._secret = self._auth = ""
            try:
                body, headers = await self._request(
                    "POST",
                    path,
                    json={
                        "account": self._username,
                        "password": self._password_hash,
                        "project": PROJECT,
                    },
                )
            except SmartValueError as err:
                reasons.append(str(err))
                last = err
                continue
            data = body.get("data")
            if not isinstance(data, dict) or not data.get("token"):
                reasons.append("brak tokenu w odpowiedzi")
                last = SmartValueError("brak tokenu")
                continue
            self._token = str(data["token"])
            self._secret = str(data.get("secret") or "")
            self._auth = str(data.get("auth") or headers.get("Auth") or "")
            return
        message = " | ".join(reasons)
        if isinstance(last, SmartValueRejected):
            raise SmartValueAuthError(message)
        raise SmartValueError(message)

    async def async_get_fields(self) -> dict[str, dict[str, Any]]:
        """Pobierz odczyty, w razie wygaśnięcia sesji zaloguj się raz ponownie."""
        if not self._token:
            await self.async_login()
            return await self._fetch()
        try:
            return await self._fetch()
        except SmartValueRejected:
            await self.async_login()
            return await self._fetch()

    async def _fetch(self) -> dict[str, dict[str, Any]]:
        fields: dict[str, dict[str, Any]] = {}
        first_error: SmartValueError | None = None
        for path in (FULL_DATA_PATH, DATA_PATH):
            try:
                body, _ = await self._request("GET", path, params=self._params)
            except SmartValueError as err:
                first_error = first_error or err
                continue
            fields.update(parse_fields(body.get("data")))
        if fields:
            return fields
        if first_error:
            raise first_error
        raise SmartValueError("chmura nie zwróciła żadnych odczytów")
