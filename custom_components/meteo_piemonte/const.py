"""Costanti per Meteo Piemonte."""

from __future__ import annotations

from datetime import timedelta

DOMAIN = "meteo_piemonte"

ATTRIBUTION = "Fonte: Arpa Piemonte - www.arpa.piemonte.it (stazioni, allerte); previsioni Open-Meteo / ItaliaMeteo-ARPAE"
ATTRIBUTION_AIR = "Qualità dell'aria e pollini: CAMS European Air Quality Forecast (Copernicus) via Open-Meteo"

ARPA_BASE_URL = "https://utility.arpa.piemonte.it/api_realtime"
OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
AIR_QUALITY_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
ALERT_CAP_URL = "https://www.arpa.piemonte.it/export/xmlcap/allerta.xml"
ALERT_WIDGET_URL = "https://www.arpa.piemonte.it/rischi_naturali/widget/comuni/{istat}/index.json"
ALERT_PAGE_URL = "https://www.arpa.piemonte.it/rischi_naturali/snippets_arpa/allerta/"
TIMEZONE = "Europe/Rome"

CONF_LATITUDE = "latitude"
CONF_LONGITUDE = "longitude"
CONF_ELEVATION = "elevation"
CONF_PLACE = "place"
CONF_QUERY = "query"

# Oltre questa distanza dalla stazione ARPA più vicina la località è fuori regione
MAX_STATION_DISTANCE_KM = 25
CONF_STATION = "station"
CONF_WIND_STATION = "wind_station"
CONF_MODEL = "model"
CONF_ARPA_INTERVAL = "arpa_interval"
CONF_FORECAST_INTERVAL = "forecast_interval"
CONF_FILL = "fill_best_match"
CONF_ALERT_ZONE = "alert_zone"
AUTO = "auto"

FALLBACK_MODEL = "best_match"
FORECAST_DAYS = 7

NO_STATION = "none"

DEFAULT_NAME = "Meteo Piemonte"
DEFAULT_ARPA_INTERVAL = 10  # minuti
DEFAULT_FORECAST_INTERVAL = 30  # minuti

# Modelli Open-Meteo selezionabili -> giorni di previsione
MODELS: dict[str, int] = {
    "italia_meteo_arpae_icon_2i": 3,
    "best_match": 7,
    "icon_seamless": 7,
    "meteofrance_seamless": 4,
    "ecmwf_ifs025": 7,
}
DEFAULT_MODEL = "italia_meteo_arpae_icon_2i"

# Quante stazioni proporre nel menu di scelta (le più vicine)
STATION_CHOICES = 40

# Lettere del tipo stazione ARPA -> sensori disponibili
# T termometro, H igrometro, P pluviometro, V anemometro, N nivometro, I idrometro
TYPE_TEMPERATURE = "T"
TYPE_HUMIDITY = "H"
TYPE_RAIN = "P"
TYPE_WIND = "V"
TYPE_SNOW = "N"
TYPE_HYDRO = "I"

ARPA_LOOKBACK = timedelta(hours=12)
# I dati ARPA arrivano con 3-4 ore di ritardo: l'entità meteo usa i valori
# della stazione come "attuali" solo se più recenti di così, altrimenti Open-Meteo.
ARPA_FRESH = timedelta(minutes=90)

# intervalli dei dati aggiuntivi
ALERT_INTERVAL = timedelta(minutes=30)
NOWCAST_INTERVAL = timedelta(minutes=10)
AIR_INTERVAL = timedelta(minutes=60)

PLATFORMS = ["weather", "sensor", "binary_sensor"]
