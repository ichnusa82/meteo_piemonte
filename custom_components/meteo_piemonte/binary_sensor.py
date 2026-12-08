"""Sensore binario: pioggia in arrivo entro un'ora."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import MeteoPiemonteConfigEntry
from .coordinator import NowcastCoordinator
from .entity import device_info

RAIN_WINDOW_MIN = 60


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MeteoPiemonteConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    async_add_entities([RainIncomingSensor(entry, entry.runtime_data.nowcast)])


class RainIncomingSensor(CoordinatorEntity[NowcastCoordinator], BinarySensorEntity):
    """Acceso se è prevista pioggia (o neve) entro i prossimi 60 minuti."""

    _attr_has_entity_name = True
    _attr_translation_key = "rain_incoming"
    _attr_attribution = "Previsione a 15 minuti: Open-Meteo"

    def __init__(self, entry: MeteoPiemonteConfigEntry, coordinator: NowcastCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_rain_incoming"
        self._attr_device_info = device_info(entry)

    @property
    def is_on(self) -> bool | None:
        d = self.coordinator.data
        if d is None:
            return None
        minutes = d.get("minutes_to_rain")
        return minutes is not None and minutes <= RAIN_WINDOW_MIN

    @property
    def icon(self) -> str:
        if not self.is_on:
            return "mdi:weather-partly-cloudy"
        return "mdi:weather-snowy" if (self.coordinator.data or {}).get("snow") else "mdi:weather-pouring"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        d = self.coordinator.data or {}
        return {
            "minuti_all_inizio": d.get("minutes_to_rain"),
            "piove_adesso": d.get("raining_now"),
            "mm_prossima_ora": d.get("next_hour_mm"),
            "neve": d.get("snow"),
        }
