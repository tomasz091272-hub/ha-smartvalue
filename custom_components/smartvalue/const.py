"""Stałe integracji SmartValue."""

from __future__ import annotations

from datetime import timedelta

DOMAIN = "smartvalue"

CONF_PN = "pn"
CONF_SN = "sn"
CONF_DEVCODE = "devcode"
CONF_DEVADDR = "devaddr"

DEFAULT_DEVCODE = "6422"
DEFAULT_DEVADDR = "4"

# Moduł wysyła dane do chmury co 5 minut, częstsze pytanie nic nie daje.
UPDATE_INTERVAL = timedelta(minutes=5)
