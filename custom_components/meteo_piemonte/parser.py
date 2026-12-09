"""Funzioni pure di elaborazione dati (senza dipendenze da Home Assistant).

Separate dal resto per poterle testare facilmente.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from math import asin, cos, radians, sin, sqrt
import re
from typing import Any

# Campi numerici restituiti da /data_pie
ARPA_FIELDS = (
    "air_temperature",
    "humidity",
    "cum_rain_1h",
    "cum_rain_3h",
    "cum_rain_6h",
    "cum_rain_12h",
    "cum_rain_24h",
    "wind",
    "wind_direction",
    "gust_of_wind",
    "gust_direction",
    "snow_height",
    "hydrometric_level",
)

CARDINALS = (
    "N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
    "S", "SSO", "SO", "OSO", "O", "ONO", "NO", "NNO",
)


def distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Distanza in km (formula dell'emisenoverso)."""
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
    return 2 * 6371.0 * asin(sqrt(a))


def cardinal(degrees: float | None) -> str | None:
    """Gradi -> punto cardinale in italiano (16 settori)."""
    if degrees is None:
        return None
    return CARDINALS[int((degrees % 360) / 22.5 + 0.5) % 16]


@dataclass
class Station:
    """Stazione dell'anagrafica ARPA."""

    code: str
    name: str
    station_type: str
    municipality: str
    province: str | None
    lat: float
    lon: float
    altitude: float | None
    distance: float = 0.0
    istat: str | None = None  # codice ISTAT del comune della stazione

    def has(self, letter: str) -> bool:
        return letter in (self.station_type or "")

    @property
    def label(self) -> str:
        return self.label_for(None)

    def label_for(self, ref_elevation: float | None) -> str:
        """Etichetta per i menu; con la quota del luogo mostra il dislivello."""
        mun = (self.municipality or "").title()
        alt = ""
        if self.altitude is not None:
            alt = f", {self.altitude:.0f} m"
            if ref_elevation is not None:
                delta = self.altitude - ref_elevation
                alt += f" (Δ {delta:+.0f} m)"
        return f"{self.name.title()} ({mun}) – {self.distance:.1f} km{alt} [{self.station_type}]"


def parse_stations(raw: list[dict[str, Any]], lat: float, lon: float) -> list[Station]:
    """Anagrafica ARPA -> stazioni ordinate per distanza."""
    stations: list[Station] = []
    for item in raw:
        s_lat, s_lon = item.get("lat"), item.get("lng")
        if s_lat is None or s_lon is None or not item.get("station_code"):
            continue
        stations.append(
            Station(
                code=str(item["station_code"]),
                name=str(item.get("name") or item["station_code"]),
                station_type=str(item.get("station_type") or ""),
                municipality=str(item.get("municipality") or ""),
                province=item.get("province_code"),
                lat=float(s_lat),
                lon=float(s_lon),
                altitude=item.get("quote"),
                distance=distance_km(lat, lon, float(s_lat), float(s_lon)),
                istat=str(item.get("municipality_code") or item.get("codice_istat_comune") or "") or None,
            )
        )
    stations.sort(key=lambda s: s.distance)
    return stations


@dataclass
class StationReading:
    """Ultimi valori validi di una stazione."""

    code: str
    last_time: datetime | None = None
    values: dict[str, float] = field(default_factory=dict)
    times: dict[str, datetime] = field(default_factory=dict)


def parse_readings(code: str, records: list[dict[str, Any]]) -> StationReading:
    """Per ogni grandezza prende l'ultimo valore non nullo (dati ARPA orari)."""
    reading = StationReading(code=code)
    parsed: list[tuple[datetime, dict[str, Any]]] = []
    for rec in records:
        try:
            when = datetime.fromisoformat(str(rec["date"]))
        except (KeyError, ValueError):
            continue
        parsed.append((when, rec))
    parsed.sort(key=lambda x: x[0])
    if not parsed:
        return reading
    reading.last_time = parsed[-1][0]
    for when, rec in parsed:  # in ordine: i più recenti sovrascrivono
        for key in ARPA_FIELDS:
            val = rec.get(key)
            if val is not None:
                reading.values[key] = float(val)
                reading.times[key] = when
    return reading


# --------------------------------------------------------------------------
# Ricerca comuni (Open-Meteo geocoding)
# --------------------------------------------------------------------------

PROVINCE_SIGLE = {
    "torino": "TO",
    "cuneo": "CN",
    "asti": "AT",
    "alessandria": "AL",
    "biella": "BI",
    "novara": "NO",
    "vercelli": "VC",
    "verbano-cusio-ossola": "VB",
}


def _sigla(admin2: str | None) -> str:
    if not admin2:
        return ""
    key = admin2.lower()
    for prefix in ("provincia di ", "provincia del ", "città metropolitana di ", "citta metropolitana di "):
        if key.startswith(prefix):
            key = key[len(prefix):]
    return PROVINCE_SIGLE.get(key.strip(), admin2)


@dataclass
class Place:
    """Località trovata dalla ricerca."""

    id: str
    name: str
    label: str
    lat: float
    lon: float
    elevation: float | None


def parse_places(results: list[dict[str, Any]] | None, region: str = "Piemonte") -> list[Place]:
    """Risultati geocoding -> località della regione, prima i comuni."""
    places: list[tuple[int, int, Place]] = []
    for r in results or []:
        if (r.get("admin1") or "").lower() != region.lower():
            continue
        if r.get("latitude") is None or r.get("longitude") is None:
            continue
        name = str(r.get("name") or "")
        sigla = _sigla(r.get("admin2"))
        comune = (r.get("admin3") or "").removeprefix("Comune di ").strip()
        is_comune = str(r.get("feature_code", "")).startswith("PPLA") or not comune or comune == name
        if is_comune:
            label = f"{name} ({sigla})" if sigla else name
        else:
            label = f"{name} – frazione di {comune} ({sigla})" if sigla else f"{name} – frazione di {comune}"
        elev = r.get("elevation")
        if elev is not None:
            label += f", {elev:.0f} m"
        places.append(
            (
                0 if is_comune else 1,
                -int(r.get("population") or 0),
                Place(
                    id=str(r.get("id") or f"{r['latitude']},{r['longitude']}"),
                    name=name,
                    label=label,
                    lat=float(r["latitude"]),
                    lon=float(r["longitude"]),
                    elevation=float(elev) if elev is not None else None,
                ),
            )
        )
    places.sort(key=lambda x: (x[0], x[1]))
    return [p for _, _, p in places]


# --------------------------------------------------------------------------
# Open-Meteo
# --------------------------------------------------------------------------


def merge_models(block: dict[str, Any] | None, models: list[str]) -> dict[str, Any]:
    """Unisce i blocchi multi-modello di Open-Meteo.

    Con più modelli le chiavi hanno il suffisso del modello
    (es. temperature_2m_italia_meteo_arpae_icon_2i). Per ogni variabile si usa
    il primo modello con valore non nullo, nell'ordine dato.
    Con un solo modello le chiavi non hanno suffisso: restituito così com'è.
    """
    if not block:
        return {}
    if len(models) == 1:
        return dict(block)
    out: dict[str, Any] = {}
    variables: set[str] = set()
    for key in block:
        for model in models:
            if key.endswith("_" + model):
                variables.add(key[: -len(model) - 1])
                break
        else:
            out[key] = block[key]  # es. "time", "interval"
    for var in variables:
        series = [block.get(f"{var}_{m}") for m in models]
        if all(isinstance(s, list) for s in series if s is not None) and any(
            isinstance(s, list) for s in series
        ):
            length = max(len(s) for s in series if s is not None)
            merged = []
            for i in range(length):
                value = None
                for s in series:
                    if s is not None and i < len(s) and s[i] is not None:
                        value = s[i]
                        break
                merged.append(value)
            out[var] = merged
        else:
            out[var] = next((s for s in series if s is not None), None)
    return out


# WMO weather code -> condizione Home Assistant (come l'integrazione open_meteo ufficiale)
WMO_TO_HA: dict[int, str] = {
    0: "sunny",
    1: "partlycloudy",
    2: "partlycloudy",
    3: "cloudy",
    45: "fog",
    48: "fog",
    51: "rainy",
    53: "rainy",
    55: "rainy",
    56: "snowy-rainy",
    57: "snowy-rainy",
    61: "rainy",
    63: "rainy",
    65: "pouring",
    66: "snowy-rainy",
    67: "snowy-rainy",
    71: "snowy",
    73: "snowy",
    75: "snowy",
    77: "snowy",
    80: "rainy",
    81: "rainy",
    82: "pouring",
    85: "snowy",
    86: "snowy",
    95: "lightning",
    96: "lightning-rainy",
    99: "lightning-rainy",
}

WET_CONDITIONS = {"rainy", "pouring", "snowy", "snowy-rainy", "lightning-rainy"}


def wmo_condition(code: float | None, is_day: float | None = 1) -> str | None:
    if code is None:
        return None
    cond = WMO_TO_HA.get(int(code))
    if cond == "sunny" and is_day == 0:
        return "clear-night"
    return cond


def local_condition(
    model_condition: str | None,
    rain_1h: float | None,
    temperature: float | None,
) -> str | None:
    """Corregge la condizione del modello con la pioggia misurata dalla stazione.

    Se il pluviometro ARPA ha registrato almeno 0.2 mm nell'ultima ora ma il
    modello non prevede precipitazioni, la condizione diventa pioggia/neve.
    """
    if rain_1h is None or rain_1h < 0.2 or model_condition in WET_CONDITIONS:
        return model_condition
    if temperature is not None and temperature <= 0.5:
        return "snowy"
    return "pouring" if rain_1h >= 4 else "rainy"


# --------------------------------------------------------------------------
# Allerte meteo-idrologiche ARPA Piemonte (CAP XML + widget comunale)
# --------------------------------------------------------------------------

ALERT_PHENOMENA = ("IDROGEOLOGICO", "IDRAULICO", "TEMPORALI", "NEVE", "VALANGHE")
ALERT_PERIODS = {"1224": "oggi", "2436": "domani"}

# livelli normalizzati (stato dei sensori) in ordine di gravità
ALERT_LEVELS = ("non_valutato", "verde", "gialla", "arancione", "rossa")
_ALERT_WORDS = {
    "BIANCO": "non_valutato",
    "BIANCA": "non_valutato",
    "VERDE": "verde",
    "GIALLO": "gialla",
    "GIALLA": "gialla",
    "ARANCIONE": "arancione",
    "ROSSO": "rossa",
    "ROSSA": "rossa",
}

# nomi delle zone di allerta (solo quelli verificati su fonti ufficiali)
ALERT_ZONE_NAMES = {
    "Piem-A": "Toce",
    "Piem-B": "Sesia, Cervo e Chiusella",
    "Piem-C": "Orco, Lanzo, bassa Val Susa e Sangone",
    "Piem-D": "",
    "Piem-E": "",
    "Piem-F": "Tanaro",
    "Piem-G": "Belbo e Bormida",
    "Piem-H": "Scrivia",
    "Piem-I": "Pianura settentrionale",
    "Piem-L": "Pianura torinese e colline",
    "Piem-M": "Pianura cuneese",
}

_ZONE_RE = re.compile(r"\bPiem-[A-M]\b")


def alert_level(word: Any) -> str | None:
    """Parola colore ARPA -> livello normalizzato."""
    if not isinstance(word, str):
        return None
    return _ALERT_WORDS.get(word.strip().upper())


def worst_level(levels: list[str | None]) -> str | None:
    vals = [lv for lv in levels if lv in ALERT_LEVELS]
    if not vals:
        return None
    return max(vals, key=ALERT_LEVELS.index)


def parse_cap(xml_text: str) -> dict[str, Any]:
    """Bollettino di allerta in formato CAP 1.2 -> dati per zona."""
    import xml.etree.ElementTree as ET

    root = ET.fromstring(xml_text)
    ns_uri = root.tag[1:].split("}")[0] if root.tag.startswith("{") else ""
    q = (lambda t: f"{{{ns_uri}}}{t}") if ns_uri else (lambda t: t)

    def text(el, tag):
        child = el.find(q(tag)) if el is not None else None
        return child.text.strip() if child is not None and child.text else None

    result: dict[str, Any] = {
        "bulletin": text(root, "identifier"),
        "sent": text(root, "sent"),
        "msg_type": text(root, "msgType"),
        "zones": {},
    }
    for info in root.findall(q("info")):
        area = info.find(q("area"))
        zone = text(area, "areaDesc")
        if not zone:
            continue
        params: dict[str, str] = {}
        for prm in info.findall(q("parameter")):
            name, value = text(prm, "valueName"), text(prm, "value")
            if name:
                params[name] = value or ""
        phenomena: dict[str, dict[str, str | None]] = {}
        for ph in ALERT_PHENOMENA:
            phenomena[ph.lower()] = {
                day: alert_level(params.get(f"{ph}_{code}")) for code, day in ALERT_PERIODS.items()
            }
        by_day = {
            day: worst_level([phenomena[ph][day] for ph in phenomena if phenomena[ph][day] != "non_valutato"])
            for day in ALERT_PERIODS.values()
        }
        effects = params.get("EFFETTI SUL TERRITORIO") or ""
        result["zones"][zone] = {
            "level": alert_level(text(info, "event")) or worst_level(list(by_day.values())),
            "today": by_day["oggi"],
            "tomorrow": by_day["domani"],
            "phenomena": phenomena,
            "onset": text(info, "onset"),
            "expires": text(info, "expires"),
            "effects": "" if effects.strip() in ("", "-") else effects.strip(),
        }
    return result


def find_zone(obj: Any) -> str | None:
    """Cerca un codice zona Piem-X in qualunque punto di una struttura JSON."""
    if isinstance(obj, str):
        m = _ZONE_RE.search(obj)
        return m.group(0) if m else None
    if isinstance(obj, dict):
        # prima le chiavi che parlano di zona/area
        keys = sorted(obj, key=lambda k: 0 if any(w in str(k).lower() for w in ("zona", "zone", "area")) else 1)
        for k in keys:
            z = find_zone(obj[k])
            if z:
                return z
    if isinstance(obj, list):
        for it in obj:
            z = find_zone(it)
            if z:
                return z
    return None


def find_current_danger(obj: Any, _in_danger: bool = False) -> str | None:
    """Livello del 'pericolo attuale' nel JSON del widget comunale.

    La struttura del file non è documentata: si cerca un ramo la cui chiave
    contiene 'pericolo' e, al suo interno, il primo valore che è un colore.
    """
    if isinstance(obj, str):
        return alert_level(obj) if _in_danger else None
    if isinstance(obj, dict):
        for k, v in obj.items():
            inside = _in_danger or "pericolo" in str(k).lower()
            if inside:
                lv = find_current_danger(v, True)
                if lv:
                    return lv
        for k, v in obj.items():
            if not _in_danger and "pericolo" not in str(k).lower() and isinstance(v, (dict, list)):
                lv = find_current_danger(v, False)
                if lv:
                    return lv
    if isinstance(obj, list):
        for it in obj:
            lv = find_current_danger(it, _in_danger)
            if lv:
                return lv
    return None


# --------------------------------------------------------------------------
# Pioggia in arrivo (Open-Meteo, dati a 15 minuti)
# --------------------------------------------------------------------------

RAIN_THRESHOLD_MM = 0.1  # mm in 15 minuti


def parse_nowcast(block: dict[str, Any] | None, now: datetime, tz) -> dict[str, Any]:
    """minutely_15 -> pioggia nella prossima ora e minuti all'inizio.

    Il valore di Open-Meteo in un istante t è la somma dei 15 minuti precedenti,
    quindi lo slot t copre l'intervallo (t-15', t].
    """
    from datetime import timedelta

    out: dict[str, Any] = {"next_hour_mm": None, "minutes_to_rain": None, "raining_now": False, "series": []}
    if not block:
        return out
    times = block.get("time") or []
    prec = block.get("precipitation") or []
    snow = block.get("snowfall") or []
    slots = []
    for i, t in enumerate(times):
        try:
            end = datetime.fromisoformat(t).replace(tzinfo=tz)
        except ValueError:
            continue
        start = end - timedelta(minutes=15)
        if end <= now:
            continue
        mm = prec[i] if i < len(prec) and prec[i] is not None else 0.0
        sn = snow[i] if i < len(snow) and snow[i] is not None else 0.0
        slots.append((start, end, float(mm), float(sn)))
    if not slots:
        return out
    hour_end = now + timedelta(minutes=60)
    out["next_hour_mm"] = round(sum(mm for s, e, mm, _ in slots if s < hour_end), 1)
    for s, e, mm, sn in slots:
        if mm >= RAIN_THRESHOLD_MM:
            out["minutes_to_rain"] = max(0, int((s - now).total_seconds() // 60))
            out["snow"] = sn > 0
            break
    out["raining_now"] = slots[0][2] >= RAIN_THRESHOLD_MM and slots[0][0] <= now
    out["series"] = [
        {"t": e.isoformat(), "mm": round(mm, 2)} for s, e, mm, _ in slots[:8]
    ]
    return out


# --------------------------------------------------------------------------
# Qualità dell'aria (indice europeo)
# --------------------------------------------------------------------------

AQI_CATEGORIES = (
    (20, "buona"),
    (40, "discreta"),
    (60, "moderata"),
    (80, "scadente"),
    (100, "molto_scadente"),
    (float("inf"), "pessima"),
)


def aqi_category(value: float | None) -> str | None:
    if value is None:
        return None
    for limit, name in AQI_CATEGORIES:
        if value <= limit:
            return name
    return None


def daily_max(hourly: dict[str, Any] | None, key: str, day: str) -> float | None:
    """Massimo orario di una variabile per il giorno 'AAAA-MM-GG'."""
    if not hourly:
        return None
    vals = [
        v for t, v in zip(hourly.get("time") or [], hourly.get(key) or [])
        if v is not None and str(t).startswith(day)
    ]
    return max(vals) if vals else None


# --------------------------------------------------------------------------
# Descrizione testuale della previsione (generata dai dati orari del modello)
# --------------------------------------------------------------------------

DAY_PARTS = (("notte", 0, 6), ("mattino", 6, 12), ("pomeriggio", 12, 18), ("sera", 18, 24))
_PART_PHRASE = {"notte": "nella notte", "mattino": "al mattino", "pomeriggio": "nel pomeriggio", "sera": "in serata"}
_WIND_DIRS = ("nord", "nord-est", "est", "sud-est", "sud", "sud-ovest", "ovest", "nord-ovest")
_SNOW_CODES = {71, 73, 75, 77, 85, 86}
_STORM_CODES = {95, 96, 99}
_FOG_CODES = {45, 48}


def _join_parts(parts: list[str]) -> str:
    """['mattino','pomeriggio'] -> 'al mattino e nel pomeriggio'."""
    ph = [_PART_PHRASE[p] for p in parts]
    if len(ph) == 1:
        return ph[0]
    if len(parts) == 4:
        return "per tutta la giornata"
    return ", ".join(ph[:-1]) + " e " + ph[-1]


def _sky(cloud: float | None, codes: list[int]) -> str:
    if codes and sum(c in _FOG_CODES for c in codes) >= max(2, len(codes) // 2):
        return "nebbia o foschie"
    if cloud is None:
        cloud = 50
    if cloud < 20:
        return "cielo sereno"
    if cloud < 50:
        return "cielo poco nuvoloso"
    if cloud < 85:
        return "cielo nuvoloso"
    return "cielo coperto"


def _wind_dir(deg: float | None) -> str:
    if deg is None:
        return ""
    return _WIND_DIRS[int((deg % 360) / 45 + 0.5) % 8]


def describe_day(
    hourly: dict[str, Any] | None,
    day: str,
    previous_max: float | None = None,
    alert: str | None = None,
    alert_details: list[str] | None = None,
) -> dict[str, Any] | None:
    """Testo in italiano della previsione per il giorno 'AAAA-MM-GG'.

    Restituisce {'summary': frase breve (< 255 caratteri), 'text': descrizione
    completa, 'parts': dettaglio per fascia oraria} oppure None senza dati.
    """
    if not hourly:
        return None
    times = hourly.get("time") or []

    def col(key):
        vals = hourly.get(key) or []
        return [vals[i] if i < len(vals) else None for i in range(len(times))]

    temp, prec, prob = col("temperature_2m"), col("precipitation"), col("precipitation_probability")
    code, cloud = col("weather_code"), col("cloud_cover")
    wind, gust, wdir = col("wind_speed_10m"), col("wind_gusts_10m"), col("wind_direction_10m")

    idx = [i for i, t in enumerate(times) if str(t).startswith(day) and temp[i] is not None]
    if len(idx) < 12:  # giornata non coperta dal modello
        return None

    parts: list[dict[str, Any]] = []
    for name, h0, h1 in DAY_PARTS:
        ii = [i for i in idx if h0 <= int(str(times[i])[11:13]) < h1]
        if not ii:
            continue
        codes = [int(code[i]) for i in ii if code[i] is not None]
        mm = sum(prec[i] or 0 for i in ii)
        rate = max((prec[i] or 0) for i in ii)
        clouds = [cloud[i] for i in ii if cloud[i] is not None]
        probs = [prob[i] for i in ii if prob[i] is not None]
        parts.append(
            {
                "part": name,
                "sky": _sky(sum(clouds) / len(clouds) if clouds else None, codes),
                "mm": round(mm, 1),
                "rate": rate,
                "snow": any(c in _SNOW_CODES for c in codes),
                "storm": any(c in _STORM_CODES for c in codes),
                "prob": max(probs) if probs else None,
            }
        )

    sentences: list[str] = []

    # cielo: fasce consecutive con lo stesso cielo vengono unite
    groups: list[tuple[str, list[str]]] = []
    for p in parts:
        if groups and groups[-1][0] == p["sky"]:
            groups[-1][1].append(p["part"])
        else:
            groups.append((p["sky"], [p["part"]]))
    phrases = []
    for i, (sky, gparts) in enumerate(groups):
        # "cielo" solo la prima volta di una serie: "cielo nuvoloso ..., coperto ..."
        if sky.startswith("cielo ") and i > 0 and groups[i - 1][0].startswith("cielo "):
            sky = sky[len("cielo "):]
        phrases.append(f"{sky} {_join_parts(gparts)}")
    sky_txt = ", ".join(phrases)
    sentences.append(sky_txt[0].upper() + sky_txt[1:] + ".")

    # precipitazioni
    wet = [p for p in parts if p["mm"] >= 0.3]
    total = round(sum(p["mm"] for p in parts), 1)
    if wet:
        snow = any(p["snow"] for p in wet)
        storm = any(p["storm"] for p in parts)
        rate = max(p["rate"] for p in wet)
        intensity = "deboli" if rate < 1 else "moderate" if rate < 4 else "forti"
        kind = "nevicate" if snow and all(p["snow"] for p in wet) else (
            "precipitazioni anche nevose" if snow else "piogge"
        )
        if kind == "nevicate":
            intensity = {"deboli": "deboli", "moderate": "moderate", "forti": "abbondanti"}[intensity]
        txt = f"{kind.capitalize()} {intensity} {_join_parts([p['part'] for p in wet])}"
        if kind == "nevicate":
            # rapporto indicativo 1 mm d'acqua ≈ 1 cm di neve fresca
            txt += f", circa {max(1, round(total))} cm di neve fresca"
        else:
            txt += f", circa {total:.1f} mm in totale".replace(".", ",")
        if storm:
            txt += ", con possibili temporali"
        sentences.append(txt + ".")
    else:
        probs = [p["prob"] for p in parts if p["prob"] is not None]
        maxp = max(probs) if probs else None
        if maxp is not None and maxp >= 30:
            sentences.append(f"Precipitazioni poco probabili (fino al {maxp:.0f}%).")
        else:
            sentences.append("Precipitazioni assenti.")

    # temperature
    tvals = [temp[i] for i in idx]
    tmin, tmax = min(tvals), max(tvals)
    ttxt = f"Temperature tra {tmin:.0f} e {tmax:.0f} °C"
    if previous_max is not None:
        diff = tmax - previous_max
        if diff >= 2:
            ttxt += f", massime in aumento ({diff:+.0f} °C rispetto a oggi)"
        elif diff <= -2:
            ttxt += f", massime in calo ({diff:+.0f} °C rispetto a oggi)"
        else:
            ttxt += ", massime stazionarie"
    sentences.append(ttxt + ".")
    if tmin <= -3:
        sentences.append("Gelate intense nelle ore notturne e al primo mattino.")
    elif tmin <= 0:
        sentences.append("Possibili gelate notturne e al primo mattino.")

    # vento
    ws = [wind[i] for i in idx if wind[i] is not None]
    gs = [gust[i] for i in idx if gust[i] is not None]
    if ws:
        wmax = max(ws)
        imax = next(i for i in idx if wind[i] == wmax)
        gmax = max(gs) if gs else None
        direction = _wind_dir(wdir[imax])
        dtxt = f" da {direction}" if direction else ""
        if wmax < 12 and (gmax is None or gmax < 30):
            sentences.append("Venti deboli.")
        else:
            level = "moderati" if wmax < 30 else "forti" if wmax < 50 else "molto forti"
            vtxt = f"Venti {level}{dtxt}"
            if gmax is not None and gmax >= 40:
                vtxt += f", raffiche fino a {gmax:.0f} km/h"
            sentences.append(vtxt + ".")

    # allerta ARPA
    if alert in ("gialla", "arancione", "rossa"):
        det = f" ({', '.join(alert_details)})" if alert_details else ""
        sentences.append(f"Allerta {alert} ARPA{det}.")

    # frase breve per lo stato del sensore
    main = groups[0][0] if len(groups) == 1 else max(groups, key=lambda g: len(g[1]))[0]
    short = main[0].upper() + main[1:]
    if wet:
        short += f", {('neve' if any(p['snow'] for p in wet) else 'pioggia')} {_join_parts([p['part'] for p in wet])}"
    short += f", {tmin:.0f}/{tmax:.0f} °C"
    return {"summary": short[:250], "text": " ".join(sentences), "parts": parts, "min": tmin, "max": tmax, "rain_mm": total}


# --------------------------------------------------------------------------
# Indice UV, zero termico e quota neve, pollini
# --------------------------------------------------------------------------

UV_CATEGORIES = (
    (3, "basso"),
    (6, "moderato"),
    (8, "alto"),
    (11, "molto_alto"),
    (float("inf"), "estremo"),
)


def uv_category(value: float | None) -> str | None:
    """Fascia di rischio dell'indice UV (scala OMS)."""
    if value is None:
        return None
    for limit, name in UV_CATEGORIES:
        if value < limit:
            return name
    return None


# differenza tipica tra zero termico e limite delle nevicate
SNOW_LINE_OFFSET_M = 300


def snow_line(freezing_level: float | None) -> int | None:
    """Stima della quota neve: zero termico meno ~300 m, arrotondata a 50 m."""
    if freezing_level is None:
        return None
    return max(0, int(round((freezing_level - SNOW_LINE_OFFSET_M) / 50.0)) * 50)


def hourly_at(hourly: dict[str, Any] | None, key: str, hour: str) -> Any:
    """Valore orario per l'ora 'AAAA-MM-GGTHH:00' (ora locale di Open-Meteo)."""
    if not hourly:
        return None
    times = hourly.get("time") or []
    values = hourly.get(key) or []
    try:
        idx = times.index(hour)
    except ValueError:
        return None
    return values[idx] if idx < len(values) else None


def daily_min(hourly: dict[str, Any] | None, key: str, day: str) -> float | None:
    """Minimo orario di una variabile per il giorno 'AAAA-MM-GG'."""
    if not hourly:
        return None
    vals = [
        v for t, v in zip(hourly.get("time") or [], hourly.get(key) or [])
        if v is not None and str(t).startswith(day)
    ]
    return min(vals) if vals else None


# (variabile Open-Meteo, chiave, soglie basso/moderato/alto in granuli/m³)
# Soglie indicative, come quelle usate dai bollettini pollinici europei.
POLLEN_TYPES = (
    ("grass_pollen", "grass", (20, 50, 200)),
    ("birch_pollen", "birch", (10, 50, 100)),
    ("alder_pollen", "alder", (10, 50, 100)),
    ("olive_pollen", "olive", (20, 50, 200)),
    ("mugwort_pollen", "mugwort", (10, 30, 50)),
    ("ragweed_pollen", "ragweed", (5, 20, 50)),
)
POLLEN_LEVELS = ("assente", "basso", "moderato", "alto", "molto_alto")


def pollen_level(value: float | None, thresholds: tuple[float, float, float]) -> str | None:
    """Livello di concentrazione di un polline."""
    if value is None:
        return None
    if value < 1:
        return "assente"
    low, mid, high = thresholds
    if value < low:
        return "basso"
    if value < mid:
        return "moderato"
    if value < high:
        return "alto"
    return "molto_alto"


def pollen_summary(current: dict[str, Any] | None) -> dict[str, Any] | None:
    """Livello complessivo (il più alto) e dettaglio per tipo. None se il dato manca del tutto."""
    current = current or {}
    detail: dict[str, Any] = {}
    worst = None
    for field, key, thr in POLLEN_TYPES:
        value = current.get(field)
        level = pollen_level(value, thr)
        if level is None:
            continue
        detail[key] = {"valore": value, "livello": level}
        if worst is None or POLLEN_LEVELS.index(level) > POLLEN_LEVELS.index(worst):
            worst = level
    if worst is None:
        return None
    return {"level": worst, "detail": detail}
