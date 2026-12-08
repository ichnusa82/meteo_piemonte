"""Config flow e options flow per Meteo Piemonte.

Passi: scelta località (ricerca comune o mappa) -> stazioni ARPA e modello.
"""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    BooleanSelector,
    LocationSelector,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
)

from .api import ArpaPiemonteApi, MeteoPiemonteError, OpenMeteoApi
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
    CONF_PLACE,
    CONF_QUERY,
    CONF_STATION,
    CONF_WIND_STATION,
    DEFAULT_ARPA_INTERVAL,
    DEFAULT_FORECAST_INTERVAL,
    DEFAULT_MODEL,
    DEFAULT_NAME,
    DOMAIN,
    MAX_STATION_DISTANCE_KM,
    MODELS,
    NO_STATION,
    STATION_CHOICES,
    TYPE_HUMIDITY,
    TYPE_RAIN,
    TYPE_TEMPERATURE,
    TYPE_WIND,
)
from .parser import ALERT_ZONE_NAMES, Place, Station

CONF_LOCATION = "location"


async def _fetch_stations(hass: HomeAssistant, lat: float, lon: float) -> list[Station]:
    api = ArpaPiemonteApi(async_get_clientsession(hass))
    return await api.stations(lat, lon)


def _weather_stations(stations: list[Station]) -> list[Station]:
    """Stazioni utili come principale: almeno temperatura, umidità o pioggia."""
    return [
        s for s in stations
        if s.has(TYPE_TEMPERATURE) or s.has(TYPE_RAIN) or s.has(TYPE_HUMIDITY)
    ][:STATION_CHOICES]


def _wind_stations(stations: list[Station]) -> list[Station]:
    return [s for s in stations if s.has(TYPE_WIND)][:20]


def _station_schema(
    stations: list[Station],
    defaults: dict[str, Any],
    with_intervals: bool,
    elevation: float | None = None,
    name: str | None = None,
) -> vol.Schema:
    main = _weather_stations(stations)
    wind = _wind_stations(stations)

    main_opts = [SelectOptionDict(value=s.code, label=s.label_for(elevation)) for s in main]
    wind_opts = [SelectOptionDict(value=NO_STATION, label="Nessuna (vento da Open-Meteo)")]
    wind_opts += [SelectOptionDict(value=s.code, label=s.label_for(elevation)) for s in wind]
    model_opts = [SelectOptionDict(value=m, label=m) for m in MODELS]

    default_main = defaults.get(CONF_STATION) or (main[0].code if main else NO_STATION)
    default_wind = defaults.get(CONF_WIND_STATION)
    if default_wind is None:
        main_st = next((s for s in main if s.code == default_main), None)
        if main_st and main_st.has(TYPE_WIND):
            default_wind = main_st.code
        else:
            default_wind = wind[0].code if wind else NO_STATION

    schema: dict[Any, Any] = {}
    if name is not None:
        schema[vol.Required(CONF_NAME, default=name)] = TextSelector()
    schema.update(
        {
            vol.Required(CONF_STATION, default=default_main): SelectSelector(
                SelectSelectorConfig(options=main_opts, mode=SelectSelectorMode.DROPDOWN)
            ),
            vol.Required(CONF_WIND_STATION, default=default_wind): SelectSelector(
                SelectSelectorConfig(options=wind_opts, mode=SelectSelectorMode.DROPDOWN)
            ),
            vol.Required(CONF_MODEL, default=defaults.get(CONF_MODEL, DEFAULT_MODEL)): SelectSelector(
                SelectSelectorConfig(
                    options=model_opts,
                    mode=SelectSelectorMode.DROPDOWN,
                    translation_key="model",
                )
            ),
            vol.Required(CONF_FILL, default=defaults.get(CONF_FILL, True)): BooleanSelector(),
        }
    )
    if with_intervals:
        zone_opts = [SelectOptionDict(value=AUTO, label="Automatica (dal comune della stazione principale)")]
        zone_opts += [
            SelectOptionDict(value=z, label=f"{z} – {n}" if n else z) for z, n in ALERT_ZONE_NAMES.items()
        ]
        schema[vol.Required(CONF_ALERT_ZONE, default=defaults.get(CONF_ALERT_ZONE, AUTO))] = SelectSelector(
            SelectSelectorConfig(options=zone_opts, mode=SelectSelectorMode.DROPDOWN)
        )
        schema[
            vol.Required(
                CONF_ARPA_INTERVAL,
                default=defaults.get(CONF_ARPA_INTERVAL, DEFAULT_ARPA_INTERVAL),
            )
        ] = NumberSelector(
            NumberSelectorConfig(min=5, max=120, step=1, unit_of_measurement="min", mode=NumberSelectorMode.BOX)
        )
        schema[
            vol.Required(
                CONF_FORECAST_INTERVAL,
                default=defaults.get(CONF_FORECAST_INTERVAL, DEFAULT_FORECAST_INTERVAL),
            )
        ] = NumberSelector(
            NumberSelectorConfig(min=15, max=360, step=5, unit_of_measurement="min", mode=NumberSelectorMode.BOX)
        )
    return vol.Schema(schema)


def _resolve(stations: list[Station], user_input: dict[str, Any]) -> dict[str, Any]:
    """Codici scelti -> dati stazione da salvare nella entry."""
    by_code = {s.code: s for s in stations}
    out = dict(user_input)
    main = by_code.get(user_input[CONF_STATION])
    wind = by_code.get(user_input[CONF_WIND_STATION])
    out[CONF_STATION] = asdict(main) if main else None
    out[CONF_WIND_STATION] = asdict(wind) if wind else None
    for key in (CONF_ARPA_INTERVAL, CONF_FORECAST_INTERVAL):
        if key in out:
            out[key] = int(out[key])
    return out


class MeteoPiemonteConfigFlow(ConfigFlow, domain=DOMAIN):
    """Configurazione da interfaccia: una entry per ogni località."""

    VERSION = 1

    def __init__(self) -> None:
        self._base: dict[str, Any] = {}
        self._stations: list[Station] = []
        self._places: list[Place] = []

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        return self.async_show_menu(step_id="user", menu_options=["search", "map"])

    # ----------------------------------------------------------- ricerca comune

    async def async_step_search(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            query = user_input[CONF_QUERY].strip()
            if len(query) < 2:
                errors[CONF_QUERY] = "too_short"
            else:
                try:
                    self._places = await OpenMeteoApi(async_get_clientsession(self.hass)).search(query)
                except MeteoPiemonteError:
                    errors["base"] = "cannot_connect"
                else:
                    if not self._places:
                        errors[CONF_QUERY] = "not_found"
                    elif len(self._places) == 1:
                        return await self._async_place_selected(self._places[0])
                    else:
                        return await self.async_step_pick()

        return self.async_show_form(
            step_id="search",
            data_schema=vol.Schema({vol.Required(CONF_QUERY): TextSelector()}),
            errors=errors,
        )

    async def async_step_pick(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            place = next((p for p in self._places if p.id == user_input[CONF_PLACE]), None)
            if place is not None:
                return await self._async_place_selected(place)
            errors["base"] = "not_found"

        options = [SelectOptionDict(value=p.id, label=p.label) for p in self._places]
        return self.async_show_form(
            step_id="pick",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_PLACE, default=self._places[0].id): SelectSelector(
                        SelectSelectorConfig(options=options, mode=SelectSelectorMode.LIST)
                    )
                }
            ),
            errors=errors,
        )

    async def _async_place_selected(self, place: Place) -> ConfigFlowResult:
        return await self._async_location(place.name, place.lat, place.lon, place.elevation, "search")

    # -------------------------------------------------------------------- mappa

    async def async_step_map(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            loc = user_input[CONF_LOCATION]
            return await self._async_location(
                DEFAULT_NAME, float(loc["latitude"]), float(loc["longitude"]), None, "map"
            )
        return self._map_form({})

    def _map_form(self, errors: dict[str, str]) -> ConfigFlowResult:
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_LOCATION,
                    default={
                        "latitude": self.hass.config.latitude,
                        "longitude": self.hass.config.longitude,
                    },
                ): LocationSelector(),
            }
        )
        return self.async_show_form(step_id="map", data_schema=schema, errors=errors)

    # -------------------------------------------------- località -> stazioni

    async def _async_location(
        self, name: str, lat: float, lon: float, elevation: float | None, origin: str
    ) -> ConfigFlowResult:
        await self.async_set_unique_id(f"{lat:.4f}_{lon:.4f}")
        self._abort_if_unique_id_configured()

        def back(error: str) -> ConfigFlowResult:
            if origin == "map":
                return self._map_form({"base": error})
            return self.async_show_form(
                step_id="search",
                data_schema=vol.Schema({vol.Required(CONF_QUERY): TextSelector()}),
                errors={"base": error},
            )

        try:
            self._stations = await _fetch_stations(self.hass, lat, lon)
        except MeteoPiemonteError:
            return back("cannot_connect")
        if not self._stations:
            return back("no_stations")
        if self._stations[0].distance > MAX_STATION_DISTANCE_KM:
            return back("too_far")

        self._base = {
            CONF_NAME: name,
            CONF_LATITUDE: lat,
            CONF_LONGITUDE: lon,
            CONF_ELEVATION: elevation,
        }
        return await self.async_step_stations()

    async def async_step_stations(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            resolved = _resolve(self._stations, user_input)
            name = (user_input.get(CONF_NAME) or self._base[CONF_NAME]).strip() or DEFAULT_NAME
            data = {
                **self._base,
                CONF_NAME: name,
                CONF_STATION: resolved[CONF_STATION],
                CONF_WIND_STATION: resolved[CONF_WIND_STATION],
            }
            options = {
                CONF_MODEL: resolved[CONF_MODEL],
                CONF_FILL: resolved[CONF_FILL],
                CONF_ARPA_INTERVAL: DEFAULT_ARPA_INTERVAL,
                CONF_FORECAST_INTERVAL: DEFAULT_FORECAST_INTERVAL,
            }
            return self.async_create_entry(title=name, data=data, options=options)

        nearest = self._stations[0]
        return self.async_show_form(
            step_id="stations",
            data_schema=_station_schema(
                self._stations,
                {},
                with_intervals=False,
                elevation=self._base.get(CONF_ELEVATION),
                name=self._base[CONF_NAME],
            ),
            description_placeholders={
                "nearest": nearest.name.title(),
                "distance": f"{nearest.distance:.1f}",
            },
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return MeteoPiemonteOptionsFlow()


class MeteoPiemonteOptionsFlow(OptionsFlow):
    """Cambio stazioni, modello e intervalli."""

    def __init__(self) -> None:
        self._stations: list[Station] = []

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        conf = {**self.config_entry.data, **self.config_entry.options}
        if not self._stations:
            try:
                self._stations = await _fetch_stations(
                    self.hass, float(conf[CONF_LATITUDE]), float(conf[CONF_LONGITUDE])
                )
            except MeteoPiemonteError:
                return self.async_abort(reason="cannot_connect")

        if user_input is not None:
            return self.async_create_entry(data=_resolve(self._stations, user_input))

        defaults = {
            CONF_STATION: (conf.get(CONF_STATION) or {}).get("code"),
            CONF_WIND_STATION: (conf.get(CONF_WIND_STATION) or {}).get("code", NO_STATION),
            CONF_MODEL: conf.get(CONF_MODEL, DEFAULT_MODEL),
            CONF_FILL: conf.get(CONF_FILL, True),
            CONF_ARPA_INTERVAL: conf.get(CONF_ARPA_INTERVAL, DEFAULT_ARPA_INTERVAL),
            CONF_FORECAST_INTERVAL: conf.get(CONF_FORECAST_INTERVAL, DEFAULT_FORECAST_INTERVAL),
            CONF_ALERT_ZONE: conf.get(CONF_ALERT_ZONE, AUTO),
        }
        return self.async_show_form(
            step_id="init",
            data_schema=_station_schema(
                self._stations, defaults, with_intervals=True, elevation=conf.get(CONF_ELEVATION)
            ),
        )
