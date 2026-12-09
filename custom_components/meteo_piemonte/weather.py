"""Entità weather: previsioni Open-Meteo + misure ARPA quando recenti."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.weather import (
    Forecast,
    WeatherEntity,
    WeatherEntityFeature,
)
from homeassistant.const import (
    UnitOfLength,
    UnitOfPrecipitationDepth,
    UnitOfPressure,
    UnitOfSpeed,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from . import MeteoPiemonteConfigEntry
from .const import ARPA_FRESH, ATTRIBUTION, CONF_LATITUDE, CONF_LONGITUDE, TIMEZONE
from .coordinator import ForecastCoordinator, MeteoPiemonteData
from .entity import device_info
from .parser import StationReading, hourly_at, local_condition, snow_line, wmo_condition


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MeteoPiemonteConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    async_add_entities([MeteoPiemonteWeather(entry, entry.runtime_data)])


def _parse_local(value: str) -> datetime:
    """Orari Open-Meteo (senza offset, in Europe/Rome) -> datetime con fuso."""
    naive = datetime.fromisoformat(value)
    return naive.replace(tzinfo=dt_util.get_time_zone(TIMEZONE))


def _at(series: dict[str, Any], key: str, idx: int) -> Any:
    values = series.get(key)
    if not isinstance(values, list) or idx >= len(values):
        return None
    return values[idx]


class MeteoPiemonteWeather(CoordinatorEntity[ForecastCoordinator], WeatherEntity):
    """Meteo della località configurata."""

    _attr_has_entity_name = True
    _attr_name = None
    _attr_attribution = ATTRIBUTION
    _attr_native_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_native_pressure_unit = UnitOfPressure.HPA
    _attr_native_wind_speed_unit = UnitOfSpeed.KILOMETERS_PER_HOUR
    _attr_native_precipitation_unit = UnitOfPrecipitationDepth.MILLIMETERS
    _attr_native_visibility_unit = UnitOfLength.KILOMETERS
    _attr_supported_features = (
        WeatherEntityFeature.FORECAST_DAILY | WeatherEntityFeature.FORECAST_HOURLY
    )

    def __init__(self, entry: MeteoPiemonteConfigEntry, data: MeteoPiemonteData) -> None:
        super().__init__(data.forecast)
        self._data = data
        conf = {**entry.data, **entry.options}
        self._lat = conf.get(CONF_LATITUDE)
        self._lon = conf.get(CONF_LONGITUDE)
        self._attr_unique_id = f"{entry.entry_id}_weather"
        self._attr_device_info = device_info(entry)

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        # aggiorna lo stato anche quando arrivano nuove misure ARPA
        self.async_on_remove(
            self._data.arpa.async_add_listener(self.async_write_ha_state)
        )

    @callback
    def _handle_coordinator_update(self) -> None:
        super()._handle_coordinator_update()
        assert self.coordinator.config_entry
        self.coordinator.config_entry.async_create_task(
            self.hass, self.async_update_listeners(None)
        )

    # ------------------------------------------------------------------ helpers

    @property
    def _current(self) -> dict[str, Any]:
        return (self.coordinator.data or {}).get("current") or {}

    def _fresh(self, reading: StationReading | None, key: str) -> float | None:
        """Valore ARPA solo se misurato da poco (i dati arrivano in ritardo)."""
        if reading is None or key not in reading.values:
            return None
        when = reading.times.get(key)
        if when is None or dt_util.now() - when > ARPA_FRESH:
            return None
        return reading.values[key]

    def _reading(self, wind: bool = False) -> StationReading | None:
        st = self._data.wind_station if wind else self._data.station
        if st is None or not self._data.arpa.data:
            return None
        return self._data.arpa.data.get(st.code)

    # ----------------------------------------------------------- stato attuale

    @property
    def condition(self) -> str | None:
        cond = wmo_condition(self._current.get("weather_code"), self._current.get("is_day"))
        rain = self._fresh(self._reading(), "cum_rain_1h")
        return local_condition(cond, rain, self.native_temperature)

    @property
    def native_temperature(self) -> float | None:
        val = self._fresh(self._reading(), "air_temperature")
        return val if val is not None else self._current.get("temperature_2m")

    @property
    def native_apparent_temperature(self) -> float | None:
        return self._current.get("apparent_temperature")

    @property
    def native_dew_point(self) -> float | None:
        return self._current.get("dew_point_2m")

    @property
    def humidity(self) -> float | None:
        val = self._fresh(self._reading(), "humidity")
        return val if val is not None else self._current.get("relative_humidity_2m")

    @property
    def native_pressure(self) -> float | None:
        return self._current.get("pressure_msl")

    @property
    def cloud_coverage(self) -> float | None:
        return self._current.get("cloud_cover")

    @property
    def native_wind_speed(self) -> float | None:
        val = self._fresh(self._reading(wind=True), "wind")
        return val if val is not None else self._current.get("wind_speed_10m")

    @property
    def native_wind_gust_speed(self) -> float | None:
        val = self._fresh(self._reading(wind=True), "gust_of_wind")
        return val if val is not None else self._current.get("wind_gusts_10m")

    @property
    def wind_bearing(self) -> float | None:
        val = self._fresh(self._reading(wind=True), "wind_direction")
        return val if val is not None else self._current.get("wind_direction_10m")

    def _hour_value(self, key: str) -> Any:
        hourly = (self.coordinator.data or {}).get("hourly") or {}
        hour = dt_util.now(dt_util.get_time_zone(TIMEZONE)).strftime("%Y-%m-%dT%H:00")
        return hourly_at(hourly, key, hour)

    @property
    def uv_index(self) -> float | None:
        return self._hour_value("uv_index")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data or {}
        attrs: dict[str, Any] = {
            "modelli": data.get("models"),
            # posizione della località: usata dalla card per centrare il radar
            "latitude": self._lat,
            "longitude": self._lon,
        }
        if self._data.station:
            attrs["stazione_arpa"] = self._data.station.name.title()
        freezing = self._hour_value("freezing_level_height")
        if freezing is not None:
            attrs["zero_termico"] = round(freezing)
            attrs["quota_neve"] = snow_line(freezing)
        daily = data.get("daily") or {}
        if daily.get("uv_index_max"):
            attrs["uv_max_oggi"] = daily["uv_index_max"][0]
        return attrs

    # --------------------------------------------------------------- previsioni

    async def async_forecast_daily(self) -> list[Forecast] | None:
        daily = (self.coordinator.data or {}).get("daily") or {}
        out: list[Forecast] = []
        for idx, day in enumerate(daily.get("time") or []):
            tmax = _at(daily, "temperature_2m_max", idx)
            if tmax is None:
                continue
            out.append(
                Forecast(
                    datetime=_parse_local(day).isoformat(),
                    condition=wmo_condition(_at(daily, "weather_code", idx)),
                    native_temperature=tmax,
                    native_templow=_at(daily, "temperature_2m_min", idx),
                    native_precipitation=_at(daily, "precipitation_sum", idx),
                    precipitation_probability=_at(daily, "precipitation_probability_max", idx),
                    native_wind_speed=_at(daily, "wind_speed_10m_max", idx),
                    native_wind_gust_speed=_at(daily, "wind_gusts_10m_max", idx),
                    wind_bearing=_at(daily, "wind_direction_10m_dominant", idx),
                    uv_index=_at(daily, "uv_index_max", idx),
                )
            )
        return out

    async def async_forecast_hourly(self) -> list[Forecast] | None:
        hourly = (self.coordinator.data or {}).get("hourly") or {}
        now = dt_util.now().replace(minute=0, second=0, microsecond=0)
        out: list[Forecast] = []
        for idx, hour in enumerate(hourly.get("time") or []):
            when = _parse_local(hour)
            temp = _at(hourly, "temperature_2m", idx)
            if when < now or temp is None:
                continue
            out.append(
                Forecast(
                    datetime=when.isoformat(),
                    condition=wmo_condition(
                        _at(hourly, "weather_code", idx), _at(hourly, "is_day", idx)
                    ),
                    native_temperature=temp,
                    native_apparent_temperature=_at(hourly, "apparent_temperature", idx),
                    native_dew_point=_at(hourly, "dew_point_2m", idx),
                    humidity=_at(hourly, "relative_humidity_2m", idx),
                    native_precipitation=_at(hourly, "precipitation", idx),
                    precipitation_probability=_at(hourly, "precipitation_probability", idx),
                    cloud_coverage=_at(hourly, "cloud_cover", idx),
                    native_pressure=_at(hourly, "pressure_msl", idx),
                    native_wind_speed=_at(hourly, "wind_speed_10m", idx),
                    native_wind_gust_speed=_at(hourly, "wind_gusts_10m", idx),
                    wind_bearing=_at(hourly, "wind_direction_10m", idx),
                    uv_index=_at(hourly, "uv_index", idx),
                )
            )
        return out
