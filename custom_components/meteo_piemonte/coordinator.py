"""Coordinatori di aggiornamento per Meteo Piemonte."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from homeassistant.util import dt as dt_util

from .api import ArpaPiemonteApi, MeteoPiemonteError, OpenMeteoApi
from .const import AIR_INTERVAL, ALERT_INTERVAL, AUTO, DOMAIN, NOWCAST_INTERVAL, TIMEZONE
from .parser import (
    ALERT_ZONE_NAMES,
    Station,
    StationReading,
    find_current_danger,
    find_zone,
    parse_nowcast,
)

_LOGGER = logging.getLogger(__name__)


class ArpaCoordinator(DataUpdateCoordinator[dict[str, StationReading]]):
    """Letture delle stazioni ARPA scelte (chiave = codice stazione)."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        api: ArpaPiemonteApi,
        codes: list[str],
        interval: int,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN}_arpa",
            update_interval=timedelta(minutes=interval),
        )
        self._api = api
        self._codes = codes

    async def _async_update_data(self) -> dict[str, StationReading]:
        result: dict[str, StationReading] = {}
        errors: list[str] = []
        for code in self._codes:
            try:
                result[code] = await self._api.readings(code)
            except MeteoPiemonteError as err:
                errors.append(str(err))
                # mantieni l'ultimo dato buono se c'è
                if self.data and code in self.data:
                    result[code] = self.data[code]
        if errors and not result:
            raise UpdateFailed("; ".join(errors))
        for err in errors:
            _LOGGER.warning("ARPA Piemonte: %s", err)
        return result


class ForecastCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Previsioni Open-Meteo."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        api: OpenMeteoApi,
        lat: float,
        lon: float,
        model: str,
        fill: bool,
        interval: int,
        elevation: float | None = None,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN}_forecast",
            update_interval=timedelta(minutes=interval),
        )
        self._api = api
        self._lat = lat
        self._lon = lon
        self._model = model
        self._fill = fill
        self._elevation = elevation

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            return await self._api.forecast(
                self._lat, self._lon, self._model, self._fill, self._elevation
            )
        except MeteoPiemonteError as err:
            raise UpdateFailed(str(err)) from err


class AlertCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Bollettino di allerta ARPA per la zona della località + pericolo attuale del comune."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        api: ArpaPiemonteApi,
        zone_setting: str,
        station: Station | None,
        lat: float,
        lon: float,
    ) -> None:
        super().__init__(
            hass, _LOGGER, config_entry=entry, name=f"{DOMAIN}_allerta", update_interval=ALERT_INTERVAL
        )
        self._api = api
        self._zone_setting = zone_setting or AUTO
        self._station = station
        self._lat, self._lon = lat, lon
        self._istat: str | None = station.istat if station else None
        self._auto_zone: str | None = None

    async def _resolve_istat(self) -> str | None:
        """Codice ISTAT del comune della stazione principale (anche per entry vecchie)."""
        if self._istat or self._station is None:
            return self._istat
        stations = await self._api.stations(self._lat, self._lon)
        match = next((s for s in stations if s.code == self._station.code), None)
        self._istat = match.istat if match else None
        return self._istat

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            bulletin = await self._api.alert_bulletin()
        except MeteoPiemonteError as err:
            raise UpdateFailed(str(err)) from err

        widget: dict[str, Any] | None = None
        try:
            istat = await self._resolve_istat()
            if istat:
                widget = await self._api.comune_widget(istat)
        except MeteoPiemonteError as err:
            _LOGGER.debug("Widget comunale ARPA non disponibile: %s", err)

        if self._zone_setting != AUTO:
            zone = self._zone_setting
        else:
            if widget and not self._auto_zone:
                self._auto_zone = find_zone(widget)
            zone = self._auto_zone
        zones = bulletin.get("zones") or {}
        if zone and zone not in zones:
            _LOGGER.warning("Zona di allerta %s non presente nel bollettino", zone)
        if not zone:
            _LOGGER.warning(
                "Zona di allerta non determinata in automatico: sceglila nelle opzioni dell'integrazione"
            )
        return {
            "zone": zone,
            "zone_name": ALERT_ZONE_NAMES.get(zone or "", ""),
            "zone_auto": self._zone_setting == AUTO,
            "bulletin": bulletin.get("bulletin"),
            "sent": bulletin.get("sent"),
            "data": zones.get(zone) if zone else None,
            "danger_now": find_current_danger(widget) if widget else None,
            "istat": self._istat,
        }


class NowcastCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Pioggia nelle prossime 2 ore (Open-Meteo, passo 15 minuti)."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, api: OpenMeteoApi, lat: float, lon: float) -> None:
        super().__init__(
            hass, _LOGGER, config_entry=entry, name=f"{DOMAIN}_pioggia", update_interval=NOWCAST_INTERVAL
        )
        self._api = api
        self._lat, self._lon = lat, lon

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            block = await self._api.nowcast(self._lat, self._lon)
        except MeteoPiemonteError as err:
            raise UpdateFailed(str(err)) from err
        return parse_nowcast(block, dt_util.now(), dt_util.get_time_zone(TIMEZONE))


class AirCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Qualità dell'aria (CAMS Europa via Open-Meteo)."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, api: OpenMeteoApi, lat: float, lon: float) -> None:
        super().__init__(
            hass, _LOGGER, config_entry=entry, name=f"{DOMAIN}_aria", update_interval=AIR_INTERVAL
        )
        self._api = api
        self._lat, self._lon = lat, lon

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            return await self._api.air_quality(self._lat, self._lon)
        except MeteoPiemonteError as err:
            raise UpdateFailed(str(err)) from err


@dataclass
class MeteoPiemonteData:
    """Dati condivisi dell'integrazione (entry.runtime_data)."""

    arpa: ArpaCoordinator
    forecast: ForecastCoordinator
    station: Station | None
    wind_station: Station | None
    alert: AlertCoordinator
    nowcast: NowcastCoordinator
    air: AirCoordinator
