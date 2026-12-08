"""Meteo Piemonte: stazioni Arpa Piemonte + previsioni Open-Meteo (ICON-2I)."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from .api import ArpaPiemonteApi, OpenMeteoApi
from .const import (
    AUTO,
    CONF_ALERT_ZONE,
    CONF_ARPA_INTERVAL,
    CONF_ELEVATION,
    CONF_FILL,
    CONF_FORECAST_INTERVAL,
    CONF_LATITUDE,
    CONF_LONGITUDE,
    CONF_MODEL,
    CONF_STATION,
    CONF_WIND_STATION,
    DEFAULT_ARPA_INTERVAL,
    DEFAULT_FORECAST_INTERVAL,
    DEFAULT_MODEL,
    DOMAIN,
    PLATFORMS,
)
from .coordinator import (
    AirCoordinator,
    AlertCoordinator,
    ArpaCoordinator,
    ForecastCoordinator,
    MeteoPiemonteData,
    NowcastCoordinator,
)
from .parser import Station

type MeteoPiemonteConfigEntry = ConfigEntry[MeteoPiemonteData]

_LOGGER = logging.getLogger(__name__)

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

CARD_URL = f"/{DOMAIN}/meteo-piemonte-card.js"
CARD_FILE = Path(__file__).parent / "frontend" / "meteo-piemonte-card.js"


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Registra la card Lovelace inclusa (nessuna risorsa da aggiungere a mano)."""
    integration = await async_get_integration(hass, DOMAIN)
    try:
        await hass.http.async_register_static_paths(
            [StaticPathConfig(CARD_URL, str(CARD_FILE), True)]
        )
    except RuntimeError:
        # percorso già registrato (es. ricarica)
        _LOGGER.debug("Percorso card già registrato")
    # ?v= forza il browser a ricaricare la card quando cambia versione
    add_extra_js_url(hass, f"{CARD_URL}?v={integration.version}")
    return True


def station_from_dict(data: dict[str, Any] | None) -> Station | None:
    if not data:
        return None
    return Station(**data)


def entry_config(entry: ConfigEntry) -> dict[str, Any]:
    """Dati della entry con le opzioni che sovrascrivono."""
    return {**entry.data, **entry.options}


async def async_setup_entry(hass: HomeAssistant, entry: MeteoPiemonteConfigEntry) -> bool:
    conf = entry_config(entry)
    session = async_get_clientsession(hass)

    station = station_from_dict(conf.get(CONF_STATION))
    wind_station = station_from_dict(conf.get(CONF_WIND_STATION))

    codes: list[str] = []
    for st in (station, wind_station):
        if st and st.code not in codes:
            codes.append(st.code)

    arpa = ArpaCoordinator(
        hass,
        entry,
        ArpaPiemonteApi(session),
        codes,
        int(conf.get(CONF_ARPA_INTERVAL, DEFAULT_ARPA_INTERVAL)),
    )
    forecast = ForecastCoordinator(
        hass,
        entry,
        OpenMeteoApi(session),
        float(conf[CONF_LATITUDE]),
        float(conf[CONF_LONGITUDE]),
        conf.get(CONF_MODEL, DEFAULT_MODEL),
        bool(conf.get(CONF_FILL, True)),
        int(conf.get(CONF_FORECAST_INTERVAL, DEFAULT_FORECAST_INTERVAL)),
        conf.get(CONF_ELEVATION),
    )

    lat, lon = float(conf[CONF_LATITUDE]), float(conf[CONF_LONGITUDE])
    arpa_api = ArpaPiemonteApi(session)
    om_api = OpenMeteoApi(session)
    alert = AlertCoordinator(hass, entry, arpa_api, conf.get(CONF_ALERT_ZONE, AUTO), station, lat, lon)
    nowcast = NowcastCoordinator(hass, entry, om_api, lat, lon)
    air = AirCoordinator(hass, entry, om_api, lat, lon)

    await forecast.async_config_entry_first_refresh()
    if codes:
        await arpa.async_config_entry_first_refresh()
    # dati aggiuntivi: se una fonte non risponde l'integrazione parte lo stesso
    for extra in (alert, nowcast, air):
        await extra.async_refresh()

    entry.runtime_data = MeteoPiemonteData(
        arpa=arpa,
        forecast=forecast,
        station=station,
        wind_station=wind_station,
        alert=alert,
        nowcast=nowcast,
        air=air,
    )
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    return True


async def _async_reload(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: MeteoPiemonteConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
