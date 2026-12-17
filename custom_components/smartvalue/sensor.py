"""Czujniki tworzone z pól, które zwraca chmura."""

from __future__ import annotations

import math
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_PN, DOMAIN
from .coordinator import SmartValueCoordinator

UNITS: dict[str, tuple[str, SensorDeviceClass | None, SensorStateClass]] = {
    "v": ("V", SensorDeviceClass.VOLTAGE, SensorStateClass.MEASUREMENT),
    "a": ("A", SensorDeviceClass.CURRENT, SensorStateClass.MEASUREMENT),
    "w": ("W", SensorDeviceClass.POWER, SensorStateClass.MEASUREMENT),
    "kw": ("kW", SensorDeviceClass.POWER, SensorStateClass.MEASUREMENT),
    "va": ("VA", SensorDeviceClass.APPARENT_POWER, SensorStateClass.MEASUREMENT),
    "hz": ("Hz", SensorDeviceClass.FREQUENCY, SensorStateClass.MEASUREMENT),
    "kwh": ("kWh", SensorDeviceClass.ENERGY, SensorStateClass.TOTAL_INCREASING),
    "°c": ("°C", SensorDeviceClass.TEMPERATURE, SensorStateClass.MEASUREMENT),
    "℃": ("°C", SensorDeviceClass.TEMPERATURE, SensorStateClass.MEASUREMENT),
    "%": ("%", None, SensorStateClass.MEASUREMENT),
}

# Polskie nazwy najważniejszych pól. Pozostałe zachowują nazwę z chmury.
NAMES = {
    "bt_battery_capacity": "Bateria naładowanie",
    "bt_battery_voltage": "Bateria napięcie",
    "bt_battery_current": "Bateria prąd",
    "bt_bms_battery_voltage": "Bateria napięcie BMS",
    "bt_bms_battery_current": "Bateria prąd BMS",
    "battery_active_discharging_power": "Bateria moc",
    "pv_output_power": "PV moc",
    "pv_voltage": "PV1 napięcie",
    "load_active_power": "Obciążenie moc",
    "grid_active_sell_power": "Sieć moc",
    "bc_phase_a_inverter_voltage": "Falownik napięcie",
    "energy_today": "PV energia dziś",
    "energy_total": "PV energia łącznie",
    "energy_today_to_grid": "Oddane dziś",
    "energy_total_to_grid": "Oddane łącznie",
    "energy_total_from_grid": "Pobrane łącznie",
    "load_energy_today": "Zużycie dziś",
    "load_energy_total": "Zużycie łącznie",
    "battery_energy_today_charge": "Bateria ładowanie dziś",
    "battery_energy_today_discharge": "Bateria rozładowanie dziś",
}


def to_number(value: Any) -> float | None:
    """Zwróć liczbę albo None."""
    try:
        number = float(str(value).strip())
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Dodaj czujnik dla każdego pola, także tych, które pojawią się później."""
    coordinator: SmartValueCoordinator = entry.runtime_data
    known: set[str] = set()

    @callback
    def add_new() -> None:
        new = [key for key in coordinator.data if key not in known]
        known.update(new)
        async_add_entities(SmartValueSensor(coordinator, entry, key) for key in new)

    add_new()
    entry.async_on_unload(coordinator.async_add_listener(add_new))


class SmartValueSensor(CoordinatorEntity[SmartValueCoordinator], SensorEntity):
    """Jedno pole falownika."""

    _attr_has_entity_name = True

    def __init__(
        self, coordinator: SmartValueCoordinator, entry: ConfigEntry, key: str
    ) -> None:
        super().__init__(coordinator)
        self._key = key
        field = coordinator.data[key]
        pn = entry.data[CONF_PN].strip()
        self._attr_unique_id = f"{pn}_{key}"
        self._attr_name = NAMES.get(key, field["title"])
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, pn)},
            name="Falownik przyczepa",
            manufacturer="Eybond / SmartValue",
            model=f"Protokół {entry.data['devcode']}",
        )
        setting = "_ctrl_" in key
        mapped = UNITS.get(field["unit"].lower())
        self._numeric = mapped is not None
        if mapped:
            unit, device_class, state_class = mapped
            if key == "bt_battery_capacity":
                device_class = SensorDeviceClass.BATTERY
            self._attr_native_unit_of_measurement = unit
            self._attr_device_class = device_class
            # Ustawienia falownika nie są pomiarami, więc bez statystyk.
            self._attr_state_class = None if setting else state_class
        if setting or not mapped:
            self._attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def available(self) -> bool:
        """Pole zniknęło z odpowiedzi = niedostępne."""
        return super().available and self._key in self.coordinator.data

    @property
    def native_value(self) -> float | str | None:
        """Ostatnia wartość z chmury."""
        field = self.coordinator.data.get(self._key)
        if field is None or field["value"] in (None, ""):
            return None
        if self._numeric:
            return to_number(field["value"])
        return str(field["value"])[:255]
