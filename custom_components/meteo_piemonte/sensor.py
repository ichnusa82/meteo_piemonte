"""Sensori: misure delle stazioni ARPA e riepilogo previsioni."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    DEGREE,
    PERCENTAGE,
    EntityCategory,
    UnitOfLength,
    UnitOfPrecipitationDepth,
    UnitOfSpeed,
    UnitOfTemperature,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant

try:  # Home Assistant 2026.x e successivi
    from homeassistant.const import UnitOfDensity

    UG_M3 = UnitOfDensity.MICROGRAMS_PER_CUBIC_METER
except ImportError:  # versioni precedenti
    from homeassistant.const import CONCENTRATION_MICROGRAMS_PER_CUBIC_METER as UG_M3
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from . import MeteoPiemonteConfigEntry
from .const import (
    ALERT_PAGE_URL,
    ATTRIBUTION,
    ATTRIBUTION_AIR,
    TYPE_HUMIDITY,
    TYPE_HYDRO,
    TYPE_RAIN,
    TYPE_SNOW,
    TYPE_TEMPERATURE,
    TYPE_WIND,
    TIMEZONE,
)
from .coordinator import (
    AirCoordinator,
    AlertCoordinator,
    ArpaCoordinator,
    ForecastCoordinator,
    MeteoPiemonteData,
    NowcastCoordinator,
)
from .entity import device_info
from .parser import (
    ALERT_LEVELS,
    AQI_CATEGORIES,
    POLLEN_LEVELS,
    POLLEN_TYPES,
    Station,
    aqi_category,
    cardinal,
    daily_max,
    daily_min,
    describe_day,
    hourly_at,
    pollen_level,
    pollen_summary,
    snow_line,
    uv_category,
)

# --------------------------------------------------------------------------
# Sensori ARPA
# --------------------------------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class ArpaSensorDescription(SensorEntityDescription):
    field: str
    letter: str
    wind_station: bool = False


ARPA_SENSORS: tuple[ArpaSensorDescription, ...] = (
    ArpaSensorDescription(
        key="temperature",
        translation_key="temperature",
        field="air_temperature",
        letter=TYPE_TEMPERATURE,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    ),
    ArpaSensorDescription(
        key="humidity",
        translation_key="humidity",
        field="humidity",
        letter=TYPE_HUMIDITY,
        device_class=SensorDeviceClass.HUMIDITY,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
    ),
    *(
        ArpaSensorDescription(
            key=f"rain_{h}h",
            translation_key=f"rain_{h}h",
            field=f"cum_rain_{h}h",
            letter=TYPE_RAIN,
            device_class=SensorDeviceClass.PRECIPITATION,
            state_class=SensorStateClass.MEASUREMENT,
            native_unit_of_measurement=UnitOfPrecipitationDepth.MILLIMETERS,
            suggested_display_precision=1,
            entity_registry_enabled_default=h in (1, 24),
        )
        for h in (1, 3, 6, 12, 24)
    ),
    ArpaSensorDescription(
        key="wind_speed",
        translation_key="wind_speed",
        field="wind",
        letter=TYPE_WIND,
        wind_station=True,
        device_class=SensorDeviceClass.WIND_SPEED,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfSpeed.KILOMETERS_PER_HOUR,
    ),
    ArpaSensorDescription(
        key="wind_gust",
        translation_key="wind_gust",
        field="gust_of_wind",
        letter=TYPE_WIND,
        wind_station=True,
        device_class=SensorDeviceClass.WIND_SPEED,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfSpeed.KILOMETERS_PER_HOUR,
    ),
    ArpaSensorDescription(
        key="wind_direction",
        translation_key="wind_direction",
        field="wind_direction",
        letter=TYPE_WIND,
        wind_station=True,
        native_unit_of_measurement=DEGREE,
        icon="mdi:compass-outline",
    ),
    ArpaSensorDescription(
        key="snow_height",
        translation_key="snow_height",
        field="snow_height",
        letter=TYPE_SNOW,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfLength.CENTIMETERS,
        icon="mdi:snowflake",
    ),
    ArpaSensorDescription(
        key="hydrometric_level",
        translation_key="hydrometric_level",
        field="hydrometric_level",
        letter=TYPE_HYDRO,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfLength.METERS,
        suggested_display_precision=2,
        icon="mdi:waves-arrow-up",
    ),
)

# --------------------------------------------------------------------------
# Sensori previsione (oggi = indice 0, domani = indice 1)
# --------------------------------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class ForecastSensorDescription(SensorEntityDescription):
    daily_key: str
    day: int


FORECAST_SENSORS: tuple[ForecastSensorDescription, ...] = tuple(
    ForecastSensorDescription(
        key=f"{name}_{day_name}",
        translation_key=f"{name}_{day_name}",
        daily_key=daily_key,
        day=day,
        device_class=dev_class,
        native_unit_of_measurement=unit,
        icon=icon,
    )
    for day, day_name in ((0, "today"), (1, "tomorrow"))
    for name, daily_key, dev_class, unit, icon in (
        ("temp_max", "temperature_2m_max", SensorDeviceClass.TEMPERATURE, UnitOfTemperature.CELSIUS, None),
        ("temp_min", "temperature_2m_min", SensorDeviceClass.TEMPERATURE, UnitOfTemperature.CELSIUS, None),
        ("rain", "precipitation_sum", SensorDeviceClass.PRECIPITATION, UnitOfPrecipitationDepth.MILLIMETERS, None),
        ("rain_probability", "precipitation_probability_max", None, PERCENTAGE, "mdi:weather-pouring"),
    )
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MeteoPiemonteConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    data: MeteoPiemonteData = entry.runtime_data
    entities: list[SensorEntity] = []

    for desc in ARPA_SENSORS:
        station = data.wind_station if desc.wind_station else data.station
        if station is None or not station.has(desc.letter):
            continue
        entities.append(ArpaSensor(entry, data.arpa, station, desc))

    if data.station is not None:
        entities.append(ArpaLastUpdateSensor(entry, data.arpa, data.station))

    entities.extend(ForecastSensor(entry, data.forecast, desc) for desc in FORECAST_SENSORS)
    entities.extend(AlertSensor(entry, data.alert, desc) for desc in ALERT_SENSORS)
    entities.extend(NowcastSensor(entry, data.nowcast, kind) for kind in ("rain_next_hour", "minutes_to_rain"))
    entities.extend(AirSensor(entry, data.air, desc) for desc in AIR_SENSORS)
    entities.append(AirCategorySensor(entry, data.air))
    entities.extend(PollenSensor(entry, data.air, field, key, thr) for field, key, thr in POLLEN_TYPES)
    entities.append(PollenSummarySensor(entry, data.air))
    entities.append(ForecastTextSensor(entry, data))
    entities.append(UvIndexSensor(entry, data.forecast))
    entities.extend(FreezingLevelSensor(entry, data.forecast, kind) for kind in ("freezing_level", "snow_line"))
    async_add_entities(entities)


class ArpaSensor(CoordinatorEntity[ArpaCoordinator], SensorEntity):
    """Grandezza misurata da una stazione ARPA."""

    _attr_has_entity_name = True
    _attr_attribution = ATTRIBUTION
    entity_description: ArpaSensorDescription

    def __init__(
        self,
        entry: MeteoPiemonteConfigEntry,
        coordinator: ArpaCoordinator,
        station: Station,
        description: ArpaSensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._station = station
        self._attr_unique_id = f"{entry.entry_id}_arpa_{description.key}"
        self._attr_device_info = device_info(entry)

    def _reading(self):
        return (self.coordinator.data or {}).get(self._station.code)

    @property
    def available(self) -> bool:
        reading = self._reading()
        return super().available and reading is not None and self.entity_description.field in reading.values

    @property
    def native_value(self) -> float | None:
        reading = self._reading()
        if reading is None:
            return None
        return reading.values.get(self.entity_description.field)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        reading = self._reading()
        when = reading.times.get(self.entity_description.field) if reading else None
        attrs: dict[str, Any] = {
            "stazione": self._station.name.title(),
            "codice_stazione": self._station.code,
            "comune": self._station.municipality.title(),
            "quota_m": self._station.altitude,
            "distanza_km": round(self._station.distance, 1),
            "ora_misura": when.isoformat() if when else None,
        }
        if self.entity_description.key == "wind_direction":
            attrs["cardinale"] = cardinal(self.native_value)
        return attrs


class ArpaLastUpdateSensor(CoordinatorEntity[ArpaCoordinator], SensorEntity):
    """Ora dell'ultimo dato pubblicato dalla stazione principale."""

    _attr_has_entity_name = True
    _attr_translation_key = "last_measure"
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self, entry: MeteoPiemonteConfigEntry, coordinator: ArpaCoordinator, station: Station
    ) -> None:
        super().__init__(coordinator)
        self._station = station
        self._attr_unique_id = f"{entry.entry_id}_arpa_last_measure"
        self._attr_device_info = device_info(entry)

    @property
    def native_value(self) -> datetime | None:
        reading = (self.coordinator.data or {}).get(self._station.code)
        return reading.last_time if reading else None


class ForecastSensor(CoordinatorEntity[ForecastCoordinator], SensorEntity):
    """Valore giornaliero previsto (oggi / domani)."""

    _attr_has_entity_name = True
    _attr_attribution = ATTRIBUTION
    entity_description: ForecastSensorDescription

    def __init__(
        self,
        entry: MeteoPiemonteConfigEntry,
        coordinator: ForecastCoordinator,
        description: ForecastSensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{entry.entry_id}_forecast_{description.key}"
        self._attr_device_info = device_info(entry)

    @property
    def native_value(self) -> float | None:
        daily = (self.coordinator.data or {}).get("daily") or {}
        values = daily.get(self.entity_description.daily_key)
        day = self.entity_description.day
        if not isinstance(values, list) or day >= len(values):
            return None
        return values[day]


# --------------------------------------------------------------------------
# Allerte meteo-idrologiche ARPA
# --------------------------------------------------------------------------

ALERT_ICONS = {
    "verde": "mdi:shield-check-outline",
    "gialla": "mdi:alert-outline",
    "arancione": "mdi:alert",
    "rossa": "mdi:alert-octagon",
    "non_valutato": "mdi:shield-off-outline",
}


@dataclass(frozen=True, kw_only=True)
class AlertSensorDescription(SensorEntityDescription):
    value_fn: Callable[[dict[str, Any]], str | None]


ALERT_SENSORS: tuple[AlertSensorDescription, ...] = (
    AlertSensorDescription(
        key="alert",
        translation_key="alert",
        value_fn=lambda d: (d.get("data") or {}).get("level"),
    ),
    AlertSensorDescription(
        key="alert_today",
        translation_key="alert_today",
        value_fn=lambda d: (d.get("data") or {}).get("today"),
    ),
    AlertSensorDescription(
        key="alert_tomorrow",
        translation_key="alert_tomorrow",
        value_fn=lambda d: (d.get("data") or {}).get("tomorrow"),
    ),
    AlertSensorDescription(
        key="danger_now",
        translation_key="danger_now",
        value_fn=lambda d: d.get("danger_now"),
    ),
)


class AlertSensor(CoordinatorEntity[AlertCoordinator], SensorEntity):
    """Livello di allerta (verde / gialla / arancione / rossa)."""

    _attr_has_entity_name = True
    _attr_attribution = "Dati: Arpa Piemonte – Centro Funzionale (bollettino di allerta meteoidrologica)"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = list(ALERT_LEVELS)
    entity_description: AlertSensorDescription

    def __init__(
        self,
        entry: MeteoPiemonteConfigEntry,
        coordinator: AlertCoordinator,
        description: AlertSensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_device_info = device_info(entry)

    @property
    def native_value(self) -> str | None:
        return self.entity_description.value_fn(self.coordinator.data or {})

    @property
    def available(self) -> bool:
        return super().available and self.native_value is not None

    @property
    def icon(self) -> str:
        return ALERT_ICONS.get(self.native_value or "", "mdi:shield-outline")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        d = self.coordinator.data or {}
        zone = d.get("data") or {}
        attrs: dict[str, Any] = {
            "zona": d.get("zone"),
            "nome_zona": d.get("zone_name") or None,
            "bollettino": d.get("bulletin"),
            "emesso": d.get("sent"),
            "link": ALERT_PAGE_URL,
        }
        key = self.entity_description.key
        if key == "danger_now":
            attrs["descrizione"] = "Pericolo in corso sul comune (soglie superate da pluviometri o idrometri ARPA)"
            return attrs
        attrs["valido_dal"] = zone.get("onset")
        attrs["valido_fino"] = zone.get("expires")
        phen = zone.get("phenomena") or {}
        if key == "alert":
            for name, days in phen.items():
                attrs[f"{name}_oggi"] = days.get("oggi")
                attrs[f"{name}_domani"] = days.get("domani")
            attrs["effetti"] = zone.get("effects") or None
        else:
            day = "oggi" if key == "alert_today" else "domani"
            for name, days in phen.items():
                attrs[name] = days.get(day)
        return attrs


# --------------------------------------------------------------------------
# Pioggia in arrivo
# --------------------------------------------------------------------------


class NowcastSensor(CoordinatorEntity[NowcastCoordinator], SensorEntity):
    """Pioggia prevista nella prossima ora / minuti all'inizio della pioggia."""

    _attr_has_entity_name = True
    _attr_attribution = "Previsione a 15 minuti: Open-Meteo"

    def __init__(self, entry: MeteoPiemonteConfigEntry, coordinator: NowcastCoordinator, kind: str) -> None:
        super().__init__(coordinator)
        self._kind = kind
        self._attr_unique_id = f"{entry.entry_id}_{kind}"
        self._attr_device_info = device_info(entry)
        self._attr_translation_key = kind
        if kind == "rain_next_hour":
            self._attr_device_class = SensorDeviceClass.PRECIPITATION
            self._attr_state_class = SensorStateClass.MEASUREMENT
            self._attr_native_unit_of_measurement = UnitOfPrecipitationDepth.MILLIMETERS
            self._attr_suggested_display_precision = 1
        else:  # minutes_to_rain
            self._attr_device_class = SensorDeviceClass.DURATION
            self._attr_native_unit_of_measurement = UnitOfTime.MINUTES
            self._attr_icon = "mdi:timer-sand"

    @property
    def native_value(self) -> float | None:
        d = self.coordinator.data or {}
        return d.get("next_hour_mm") if self._kind == "rain_next_hour" else d.get("minutes_to_rain")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        d = self.coordinator.data or {}
        if self._kind == "rain_next_hour":
            return {"serie_15_minuti": d.get("series")}
        return {"neve": d.get("snow")}


# --------------------------------------------------------------------------
# Qualità dell'aria
# --------------------------------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class AirSensorDescription(SensorEntityDescription):
    field: str


AIR_SENSORS: tuple[AirSensorDescription, ...] = (
    AirSensorDescription(
        key="aqi",
        translation_key="aqi",
        field="european_aqi",
        device_class=SensorDeviceClass.AQI,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    AirSensorDescription(
        key="pm10",
        translation_key="pm10",
        field="pm10",
        device_class=SensorDeviceClass.PM10,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UG_M3,
        suggested_display_precision=0,
    ),
    AirSensorDescription(
        key="pm25",
        translation_key="pm25",
        field="pm2_5",
        device_class=SensorDeviceClass.PM25,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UG_M3,
        suggested_display_precision=0,
    ),
    AirSensorDescription(
        key="ozone",
        translation_key="ozone",
        field="ozone",
        device_class=SensorDeviceClass.OZONE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UG_M3,
        suggested_display_precision=0,
    ),
    AirSensorDescription(
        key="no2",
        translation_key="no2",
        field="nitrogen_dioxide",
        device_class=SensorDeviceClass.NITROGEN_DIOXIDE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UG_M3,
        suggested_display_precision=0,
        entity_registry_enabled_default=False,
    ),
)


class AirSensor(CoordinatorEntity[AirCoordinator], SensorEntity):
    """Inquinante o indice europeo della qualità dell'aria."""

    _attr_has_entity_name = True
    _attr_attribution = ATTRIBUTION_AIR
    entity_description: AirSensorDescription

    def __init__(
        self, entry: MeteoPiemonteConfigEntry, coordinator: AirCoordinator, description: AirSensorDescription
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{entry.entry_id}_air_{description.key}"
        self._attr_device_info = device_info(entry)

    @property
    def native_value(self) -> float | None:
        return ((self.coordinator.data or {}).get("current") or {}).get(self.entity_description.field)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        hourly = (self.coordinator.data or {}).get("hourly") or {}
        today = dt_util.now().date()
        field = self.entity_description.field
        attrs: dict[str, Any] = {
            "massimo_oggi": daily_max(hourly, field, today.isoformat()),
            "massimo_domani": daily_max(hourly, field, (today + timedelta(days=1)).isoformat()),
        }
        if field == "european_aqi":
            attrs["categoria"] = aqi_category(self.native_value)
        return attrs


class AirCategorySensor(CoordinatorEntity[AirCoordinator], SensorEntity):
    """Giudizio sulla qualità dell'aria (scala europea)."""

    _attr_has_entity_name = True
    _attr_translation_key = "air_quality"
    _attr_attribution = ATTRIBUTION_AIR
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = [name for _, name in AQI_CATEGORIES]
    _attr_icon = "mdi:air-filter"

    def __init__(self, entry: MeteoPiemonteConfigEntry, coordinator: AirCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_air_quality"
        self._attr_device_info = device_info(entry)

    @property
    def native_value(self) -> str | None:
        return aqi_category(((self.coordinator.data or {}).get("current") or {}).get("european_aqi"))


# --------------------------------------------------------------------------
# Previsione testuale per domani
# --------------------------------------------------------------------------


class ForecastTextSensor(CoordinatorEntity[ForecastCoordinator], SensorEntity):
    """Descrizione in italiano della previsione di domani (stato = sintesi, testo negli attributi)."""

    _attr_has_entity_name = True
    _attr_translation_key = "forecast_text_tomorrow"
    _attr_attribution = ATTRIBUTION
    _attr_icon = "mdi:text-box-outline"

    def __init__(self, entry: MeteoPiemonteConfigEntry, data: MeteoPiemonteData) -> None:
        super().__init__(data.forecast)
        self._data = data
        self._attr_unique_id = f"{entry.entry_id}_forecast_text_tomorrow"
        self._attr_device_info = device_info(entry)

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        # l'allerta di domani entra nel testo: aggiorna anche quando cambia il bollettino
        self.async_on_remove(self._data.alert.async_add_listener(self.async_write_ha_state))

    def _describe(self) -> dict[str, Any] | None:
        fc = self.coordinator.data or {}
        daily = fc.get("daily") or {}
        tomorrow = (dt_util.now().date() + timedelta(days=1)).isoformat()
        today_max = None
        days = daily.get("time") or []
        if days and daily.get("temperature_2m_max"):
            today_max = daily["temperature_2m_max"][0]
        alert_level = alert_details = None
        ad = (self._data.alert.data or {}).get("data") or {}
        if ad:
            alert_level = ad.get("tomorrow")
            alert_details = [
                name for name, d in (ad.get("phenomena") or {}).items()
                if d.get("domani") in ("gialla", "arancione", "rossa")
            ]
        return describe_day(fc.get("hourly"), tomorrow, today_max, alert_level, alert_details)

    @property
    def native_value(self) -> str | None:
        d = self._describe()
        return d["summary"] if d else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        d = self._describe()
        if not d:
            return {}
        return {
            "testo": d["text"],
            "giorno": (dt_util.now().date() + timedelta(days=1)).isoformat(),
            "minima": d["min"],
            "massima": d["max"],
            "pioggia_mm": d["rain_mm"],
            "fasce": [
                {"fascia": p["part"], "cielo": p["sky"], "mm": p["mm"], "neve": p["snow"], "temporali": p["storm"]}
                for p in d["parts"]
            ],
        }


# --------------------------------------------------------------------------
# Pollini (CAMS Europa)
# --------------------------------------------------------------------------

POLLEN_ICONS = {
    "grass": "mdi:grass",
    "birch": "mdi:tree",
    "alder": "mdi:tree-outline",
    "olive": "mdi:sprout",
    "mugwort": "mdi:flower-pollen-outline",
    "ragweed": "mdi:flower-pollen",
}


class PollenSensor(CoordinatorEntity[AirCoordinator], SensorEntity):
    """Concentrazione di un tipo di polline (granuli/m³)."""

    _attr_has_entity_name = True
    _attr_attribution = ATTRIBUTION_AIR
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = "granuli/m³"
    _attr_suggested_display_precision = 0

    def __init__(
        self,
        entry: MeteoPiemonteConfigEntry,
        coordinator: AirCoordinator,
        field: str,
        key: str,
        thresholds: tuple[float, float, float],
    ) -> None:
        super().__init__(coordinator)
        self._field = field
        self._thresholds = thresholds
        self._attr_translation_key = f"pollen_{key}"
        self._attr_icon = POLLEN_ICONS.get(key, "mdi:flower-pollen")
        self._attr_unique_id = f"{entry.entry_id}_pollen_{key}"
        self._attr_device_info = device_info(entry)

    @property
    def native_value(self) -> float | None:
        return ((self.coordinator.data or {}).get("current") or {}).get(self._field)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        hourly = (self.coordinator.data or {}).get("hourly") or {}
        today = dt_util.now().date()
        return {
            "livello": pollen_level(self.native_value, self._thresholds),
            "massimo_oggi": daily_max(hourly, self._field, today.isoformat()),
            "massimo_domani": daily_max(hourly, self._field, (today + timedelta(days=1)).isoformat()),
        }


class PollenSummarySensor(CoordinatorEntity[AirCoordinator], SensorEntity):
    """Livello complessivo dei pollini (il tipo più alto)."""

    _attr_has_entity_name = True
    _attr_translation_key = "pollen"
    _attr_attribution = ATTRIBUTION_AIR
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = list(POLLEN_LEVELS)
    _attr_icon = "mdi:flower-pollen"

    def __init__(self, entry: MeteoPiemonteConfigEntry, coordinator: AirCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_pollen"
        self._attr_device_info = device_info(entry)

    def _summary(self) -> dict[str, Any] | None:
        return pollen_summary((self.coordinator.data or {}).get("current"))

    @property
    def native_value(self) -> str | None:
        s = self._summary()
        return s["level"] if s else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        s = self._summary()
        if not s:
            return {}
        attrs: dict[str, Any] = {}
        for key, d in s["detail"].items():
            attrs[key] = d["valore"]
            attrs[f"{key}_livello"] = d["livello"]
        return attrs


# --------------------------------------------------------------------------
# Indice UV, zero termico e quota neve (Open-Meteo)
# --------------------------------------------------------------------------


def _local_hour() -> str:
    return dt_util.now(dt_util.get_time_zone(TIMEZONE)).strftime("%Y-%m-%dT%H:00")


class UvIndexSensor(CoordinatorEntity[ForecastCoordinator], SensorEntity):
    """Indice UV previsto per l'ora attuale."""

    _attr_has_entity_name = True
    _attr_translation_key = "uv_index"
    _attr_attribution = ATTRIBUTION
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:sun-wireless-outline"
    _attr_suggested_display_precision = 1

    def __init__(self, entry: MeteoPiemonteConfigEntry, coordinator: ForecastCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_uv_index"
        self._attr_device_info = device_info(entry)

    @property
    def native_value(self) -> float | None:
        return hourly_at((self.coordinator.data or {}).get("hourly"), "uv_index", _local_hour())

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        daily = (self.coordinator.data or {}).get("daily") or {}
        maxes = daily.get("uv_index_max") or []
        today = maxes[0] if len(maxes) > 0 else None
        return {
            "categoria": uv_category(self.native_value),
            "massimo_oggi": today,
            "categoria_massimo_oggi": uv_category(today),
            "massimo_domani": maxes[1] if len(maxes) > 1 else None,
        }


class FreezingLevelSensor(CoordinatorEntity[ForecastCoordinator], SensorEntity):
    """Zero termico previsto per l'ora attuale e quota neve stimata."""

    _attr_has_entity_name = True
    _attr_attribution = ATTRIBUTION
    _attr_device_class = SensorDeviceClass.DISTANCE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfLength.METERS
    _attr_suggested_display_precision = 0

    def __init__(self, entry: MeteoPiemonteConfigEntry, coordinator: ForecastCoordinator, kind: str) -> None:
        super().__init__(coordinator)
        self._kind = kind
        self._attr_translation_key = kind
        self._attr_icon = "mdi:snowflake-thermometer" if kind == "freezing_level" else "mdi:image-filter-hdr"
        self._attr_unique_id = f"{entry.entry_id}_{kind}"
        self._attr_device_info = device_info(entry)

    def _convert(self, value: float | None) -> float | None:
        if value is None:
            return None
        return snow_line(value) if self._kind == "snow_line" else round(value)

    @property
    def native_value(self) -> float | None:
        hourly = (self.coordinator.data or {}).get("hourly")
        return self._convert(hourly_at(hourly, "freezing_level_height", _local_hour()))

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        hourly = (self.coordinator.data or {}).get("hourly") or {}
        today = dt_util.now().date()
        tomorrow = (today + timedelta(days=1)).isoformat()
        attrs = {
            "minimo_oggi": self._convert(daily_min(hourly, "freezing_level_height", today.isoformat())),
            "minimo_domani": self._convert(daily_min(hourly, "freezing_level_height", tomorrow)),
            "massimo_domani": self._convert(daily_max(hourly, "freezing_level_height", tomorrow)),
        }
        if self._kind == "snow_line":
            attrs["nota"] = "Stima: zero termico meno circa 300 m"
        return attrs
