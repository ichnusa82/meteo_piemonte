"""Base comune per le entità."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_NAME
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo

from .const import DOMAIN


def device_info(entry: ConfigEntry) -> DeviceInfo:
    return DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        name=entry.data.get(CONF_NAME, "Meteo Piemonte"),
        manufacturer="Arpa Piemonte / Open-Meteo",
        model="Stazioni ARPA + ICON-2I",
        entry_type=DeviceEntryType.SERVICE,
        configuration_url="https://www.arpa.piemonte.it/rischi_naturali/snippets_arpa_graphs/map_sensori/",
    )
