"""Client per API Arpa Piemonte e Open-Meteo."""

from __future__ import annotations

import asyncio
from datetime import datetime
import logging
from typing import Any
from zoneinfo import ZoneInfo

import aiohttp

from .const import (
    AIR_QUALITY_URL,
    ALERT_CAP_URL,
    ALERT_WIDGET_URL,
    ARPA_BASE_URL,
    ARPA_LOOKBACK,
    FALLBACK_MODEL,
    FORECAST_DAYS,
    GEOCODING_URL,
    MODELS,
    OPEN_METEO_URL,
    TIMEZONE,
)
from .parser import (
    Place,
    Station,
    StationReading,
    merge_models,
    parse_cap,
    parse_places,
    parse_readings,
    parse_stations,
)

_LOGGER = logging.getLogger(__name__)

TIMEOUT = aiohttp.ClientTimeout(total=30)


class MeteoPiemonteError(Exception):
    """Errore di comunicazione con le API."""


async def _get_json(session: aiohttp.ClientSession, url: str, params: dict[str, Any] | None = None) -> Any:
    try:
        async with session.get(url, params=params, timeout=TIMEOUT) as resp:
            if resp.status != 200:
                text = await resp.text()
                raise MeteoPiemonteError(f"{url} -> HTTP {resp.status}: {text[:200]}")
            # ARPA risponde con content-type application/problem+json
            return await resp.json(content_type=None)
    except (aiohttp.ClientError, asyncio.TimeoutError) as err:
        raise MeteoPiemonteError(f"{url}: {err}") from err


async def _get_text(session: aiohttp.ClientSession, url: str) -> str:
    try:
        async with session.get(url, timeout=TIMEOUT) as resp:
            if resp.status != 200:
                raise MeteoPiemonteError(f"{url} -> HTTP {resp.status}")
            return await resp.text()
    except (aiohttp.ClientError, asyncio.TimeoutError) as err:
        raise MeteoPiemonteError(f"{url}: {err}") from err


class ArpaPiemonteApi:
    """API realtime Arpa Piemonte (https://utility.arpa.piemonte.it/api_realtime)."""

    def __init__(self, session: aiohttp.ClientSession) -> None:
        self._session = session

    async def stations(self, lat: float, lon: float) -> list[Station]:
        raw = await _get_json(self._session, f"{ARPA_BASE_URL}/pie_anag")
        if not isinstance(raw, list):
            raise MeteoPiemonteError("Anagrafica stazioni ARPA non valida")
        return parse_stations(raw, lat, lon)

    async def readings(self, code: str) -> StationReading:
        tz = ZoneInfo(TIMEZONE)
        since = (datetime.now(tz) - ARPA_LOOKBACK).strftime("%Y-%m-%dT%H:%M")
        params = {"station_code": code, "date_from": since, "page_size": 200}
        data = await _get_json(self._session, f"{ARPA_BASE_URL}/data_pie", params)
        records = (data or {}).get("data") or []
        if not records:
            # nessun dato nelle ultime ore: prova senza filtro (ultimi 3 giorni)
            params.pop("date_from")
            params["page_size"] = 1000
            data = await _get_json(self._session, f"{ARPA_BASE_URL}/data_pie", params)
            records = (data or {}).get("data") or []
        return parse_readings(code, records)

    async def alert_bulletin(self) -> dict[str, Any]:
        """Bollettino di allerta meteoidrologica (CAP XML)."""
        xml_text = await _get_text(self._session, ALERT_CAP_URL)
        try:
            return parse_cap(xml_text)
        except Exception as err:  # XML malformato
            raise MeteoPiemonteError(f"Bollettino allerta non leggibile: {err}") from err

    async def comune_widget(self, istat: str) -> dict[str, Any]:
        """Dati allerta del widget comunale ARPA (zona, pericolo attuale...)."""
        data = await _get_json(self._session, ALERT_WIDGET_URL.format(istat=istat))
        if not isinstance(data, dict):
            raise MeteoPiemonteError("Widget comunale ARPA non valido")
        return data


CURRENT_VARS = (
    "temperature_2m,relative_humidity_2m,apparent_temperature,dew_point_2m,is_day,"
    "weather_code,cloud_cover,pressure_msl,wind_speed_10m,wind_direction_10m,"
    "wind_gusts_10m,precipitation"
)
HOURLY_VARS = (
    "temperature_2m,apparent_temperature,relative_humidity_2m,dew_point_2m,"
    "precipitation_probability,precipitation,weather_code,cloud_cover,pressure_msl,"
    "wind_speed_10m,wind_direction_10m,wind_gusts_10m,is_day,uv_index,freezing_level_height"
)
POLLEN_VARS = "alder_pollen,birch_pollen,grass_pollen,mugwort_pollen,olive_pollen,ragweed_pollen"
AIR_VARS = "european_aqi,pm10,pm2_5,ozone,nitrogen_dioxide,sulphur_dioxide," + POLLEN_VARS
DAILY_VARS = (
    "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,"
    "precipitation_probability_max,wind_speed_10m_max,wind_direction_10m_dominant,"
    "wind_gusts_10m_max,sunrise,sunset,uv_index_max"
)


class OpenMeteoApi:
    """Previsioni Open-Meteo (gratuite, senza chiave)."""

    async def nowcast(self, lat: float, lon: float) -> dict[str, Any]:
        """Precipitazione a 15 minuti per le prossime 2 ore (modello migliore disponibile)."""
        params = {
            "latitude": f"{lat:.4f}",
            "longitude": f"{lon:.4f}",
            "timezone": TIMEZONE,
            "minutely_15": "precipitation,rain,snowfall",
            "forecast_minutely_15": 9,
            "past_minutely_15": 1,
        }
        data = await _get_json(self._session, OPEN_METEO_URL, params)
        if not isinstance(data, dict) or data.get("error"):
            raise MeteoPiemonteError(f"Open-Meteo 15 min: {data}")
        return data.get("minutely_15") or {}

    async def air_quality(self, lat: float, lon: float) -> dict[str, Any]:
        """Qualità dell'aria (CAMS Europa)."""
        params = {
            "latitude": f"{lat:.4f}",
            "longitude": f"{lon:.4f}",
            "timezone": TIMEZONE,
            "current": AIR_VARS,
            "hourly": "european_aqi,pm10,pm2_5,ozone,nitrogen_dioxide," + POLLEN_VARS,
            "forecast_days": 2,
        }
        data = await _get_json(self._session, AIR_QUALITY_URL, params)
        if not isinstance(data, dict) or data.get("error"):
            raise MeteoPiemonteError(f"Open-Meteo qualità aria: {data}")
        return {"current": data.get("current") or {}, "hourly": data.get("hourly") or {}}


    def __init__(self, session: aiohttp.ClientSession) -> None:
        self._session = session

    async def search(self, query: str) -> list[Place]:
        """Cerca comuni/frazioni del Piemonte per nome."""
        params = {"name": query.strip(), "count": 30, "language": "it", "countryCode": "IT", "format": "json"}
        data = await _get_json(self._session, GEOCODING_URL, params)
        return parse_places((data or {}).get("results"))

    async def forecast(
        self, lat: float, lon: float, model: str, fill: bool, elevation: float | None = None
    ) -> dict[str, Any]:
        models = [model]
        if fill and model != FALLBACK_MODEL:
            models.append(FALLBACK_MODEL)
        days = FORECAST_DAYS if len(models) > 1 else MODELS.get(model, FORECAST_DAYS)
        params = {
            "latitude": f"{lat:.4f}",
            "longitude": f"{lon:.4f}",
            "models": ",".join(models),
            "timezone": TIMEZONE,
            "forecast_days": days,
            "current": CURRENT_VARS,
            "hourly": HOURLY_VARS,
            "daily": DAILY_VARS,
        }
        if elevation is not None:
            # correzione della temperatura sulla quota reale del comune
            params["elevation"] = f"{elevation:.0f}"
        data = await _get_json(self._session, OPEN_METEO_URL, params)
        if not isinstance(data, dict) or data.get("error"):
            raise MeteoPiemonteError(f"Open-Meteo: {data.get('reason') if isinstance(data, dict) else data}")
        return {
            "current": merge_models(data.get("current"), models),
            "hourly": merge_models(data.get("hourly"), models),
            "daily": merge_models(data.get("daily"), models),
            "elevation": data.get("elevation"),
            "models": models,
        }
